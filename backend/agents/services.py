import logging
from typing import Any, Dict, List

from django.conf import settings
from django.utils import timezone
from langgraph.types import Command

from reports.models import ResearchReport
from reports.pdf_generator import generate_research_pdf
from research.models import AgentExecution, Research, ResearchSource, ResearchTask

from .workflow import (
    build_research_graph,
    register_event_listener,
    unregister_event_listener,
)

logger = logging.getLogger(__name__)


def _summarize_updates(updates: Dict[str, Any]) -> Dict[str, Any]:
    """Create a compact JSON-safe summary of agent state updates for AgentExecution logs."""
    summary: Dict[str, Any] = {}
    if "research_plan" in updates:
        plan = updates["research_plan"] or {}
        summary["objective"] = plan.get("objective", "")
        summary["questions_count"] = len(plan.get("research_questions", []))
    if "collected_sources" in updates:
        summary["sources_count"] = len(updates["collected_sources"] or [])
    if "analysis_results" in updates:
        analysis = updates["analysis_results"] or {}
        summary["insights_count"] = len(analysis.get("key_insights", []))
        summary["common_findings_count"] = len(analysis.get("common_findings", []))
    if "verification_results" in updates:
        ver = updates["verification_results"] or {}
        summary["evidence_sufficient"] = ver.get("evidence_sufficient")
        summary["unsupported_claims_count"] = len(ver.get("unsupported_claims", []))
    if "final_report" in updates:
        rep = updates["final_report"] or {}
        summary["report_title"] = rep.get("title", "")
        summary["references_count"] = len(rep.get("references", []))
    if "errors" in updates and updates["errors"]:
        summary["errors"] = updates["errors"]
    return summary


def _persist_intermediate_outputs(research: Research, updates: Dict[str, Any]) -> None:
    """Persist structured outputs from completed nodes into PostgreSQL."""
    if "research_plan" in updates and updates["research_plan"]:
        plan = updates["research_plan"]
        research.research_plan = plan
        research.save(update_fields=["research_plan", "updated_at"])

        planned_tasks = plan.get("planned_tasks") or []
        if planned_tasks and not research.tasks.exists():
            task_objs = [
                ResearchTask(
                    research=research,
                    task_name=str(t.get("task_name", f"Task {idx}"))[:250],
                    description=str(t.get("description", "")),
                    assigned_agent=str(t.get("assigned_agent", "Research Agent"))[:100],
                    execution_order=idx,
                    status="completed"
                    if "planner" in str(t.get("assigned_agent", "")).lower()
                    else "pending",
                    completed_at=timezone.now()
                    if "planner" in str(t.get("assigned_agent", "")).lower()
                    else None,
                )
                for idx, t in enumerate(planned_tasks, start=1)
            ]
            ResearchTask.objects.bulk_create(task_objs)

    if "collected_sources" in updates:
        sources: List[Dict[str, Any]] = updates["collected_sources"] or []
        existing_urls = set(research.sources.values_list("url", flat=True))
        new_source_objs = []
        for src in sources:
            url = src.get("url")
            if not url or url in existing_urls:
                continue
            existing_urls.add(url)
            new_source_objs.append(
                ResearchSource(
                    research=research,
                    title=str(src.get("title", url))[:495],
                    url=url[:1000],
                    source_type=src.get("source_type", "web"),
                    extracted_content=src.get("extracted_content", ""),
                    publication_date=str(src.get("publication_date", ""))[:95],
                    metadata=src.get("metadata") or {},
                )
            )
        if new_source_objs:
            ResearchSource.objects.bulk_create(new_source_objs, ignore_conflicts=True)

    if "analysis_results" in updates:
        research.analysis_summary = updates["analysis_results"] or {}
        research.save(update_fields=["analysis_summary", "updated_at"])

    if "verification_results" in updates:
        research.verification_summary = updates["verification_results"] or {}
        research.save(update_fields=["verification_summary", "updated_at"])

    if "final_report" in updates and updates["final_report"]:
        rep_data = updates["final_report"]
        report_obj, _ = ResearchReport.objects.update_or_create(
            research=research,
            defaults={
                "title": str(rep_data.get("title") or research.title)[:340],
                "executive_summary": rep_data.get("executive_summary", ""),
                "introduction": rep_data.get("introduction", ""),
                "methodology": rep_data.get("methodology", ""),
                "findings": rep_data.get("findings", []),
                "analysis": rep_data.get("analysis", ""),
                "key_insights": rep_data.get("key_insights", []),
                "advantages": rep_data.get("advantages", []),
                "challenges": rep_data.get("challenges", []),
                "future_opportunities": rep_data.get("future_opportunities", []),
                "conclusion": rep_data.get("conclusion", ""),
                "limitations": rep_data.get("limitations", ""),
                "references": rep_data.get("references", []),
            },
        )
        pdf_content = generate_research_pdf(report_obj)
        report_obj.pdf_file.save(pdf_content.name, pdf_content, save=True)


def _create_listener(research: Research):
    active_executions: Dict[str, AgentExecution] = {}

    def listener(research_id: str, event_type: str, payload: Dict[str, Any]):
        agent_name = payload.get("agent_name", "")
        if event_type == "agent_started":
            research.current_agent = agent_name
            research.status = "running"
            research.save(update_fields=["current_agent", "status", "updated_at"])

            exec_log = AgentExecution.objects.create(
                research=research,
                agent_name=agent_name,
                input_data={
                    "topic": research.research_topic,
                    "iteration": payload.get("iteration", 0),
                },
                status="running",
            )
            active_executions[agent_name] = exec_log
            research.tasks.filter(assigned_agent=agent_name, status="pending").update(
                status="running"
            )

        elif event_type == "agent_completed":
            updates = payload.get("updates") or {}
            exec_log = active_executions.pop(agent_name, None)
            if exec_log:
                exec_log.status = "completed"
                exec_log.execution_time = payload.get("execution_time", 0.0)
                exec_log.output_data = _summarize_updates(updates)
                exec_log.save(update_fields=["status", "execution_time", "output_data"])

            research.tasks.filter(assigned_agent=agent_name).exclude(
                status="completed"
            ).update(status="completed", completed_at=timezone.now())
            _persist_intermediate_outputs(research, updates)

        elif event_type == "agent_failed":
            exec_log = active_executions.pop(agent_name, None)
            if exec_log:
                exec_log.status = "failed"
                exec_log.execution_time = payload.get("execution_time", 0.0)
                exec_log.error_message = payload.get("error", "")
                exec_log.save(update_fields=["status", "execution_time", "error_message"])
            research.tasks.filter(assigned_agent=agent_name, status="running").update(
                status="failed"
            )

        elif event_type == "awaiting_approval":
            research.current_agent = "Human Approval"
            research.status = "awaiting_approval"
            research.save(update_fields=["current_agent", "status", "updated_at"])
            AgentExecution.objects.create(
                research=research,
                agent_name="Human Approval",
                input_data={
                    "sources_count": payload.get("sources_count", 0),
                    "unsupported_claims": payload.get("unsupported_claims", []),
                },
                status="awaiting_approval",
            )

    return listener


def _run_graph_stream(research: Research, graph_input, thread_id: str) -> None:
    graph = build_research_graph()
    config = {"configurable": {"thread_id": thread_id}}
    listener = _create_listener(research)
    register_event_listener(str(research.id), listener)

    try:
        interrupted = False
        for event in graph.stream(graph_input, config=config, stream_mode="updates"):
            if "__interrupt__" in event:
                interrupted = True

        research.refresh_from_db()
        if interrupted:
            research.status = "awaiting_approval"
            research.current_agent = "Human Approval"
            research.save(update_fields=["status", "current_agent", "updated_at"])
        elif research.status not in ("rejected", "failed"):
            state_snapshot = graph.get_state(config)
            values = getattr(state_snapshot, "values", {}) or {}
            if values.get("human_approval") == "rejected":
                research.status = "rejected"
                research.current_agent = "Rejected by Reviewer"
            else:
                research.status = "completed"
                research.current_agent = "Completed"
            research.save(update_fields=["status", "current_agent", "updated_at"])
    except Exception as exc:
        logger.exception("Research workflow failed for %s", research.id)
        research.status = "failed"
        research.error_message = str(exc)
        research.save(update_fields=["status", "error_message", "updated_at"])
        raise
    finally:
        unregister_event_listener(str(research.id))


def start_research_workflow(research_id: str) -> None:
    """Start the autonomous LangGraph workflow for a Research record."""
    research = Research.objects.select_related("user").get(id=research_id)
    research.status = "running"
    research.error_message = ""
    research.current_agent = "Planner Agent"
    research.save(update_fields=["status", "error_message", "current_agent", "updated_at"])

    initial_state = {
        "research_id": str(research.id),
        "user_query": research.research_topic,
        "description": research.description,
        "research_depth": research.research_depth,
        "maximum_sources": research.maximum_sources,
        "additional_instructions": research.additional_instructions,
        "llm_provider": research.user.preferred_llm_provider or settings.LLM_PROVIDER,
        "collected_sources": [],
        "extracted_documents": [],
        "errors": [],
        "iteration_count": 0,
        "max_iterations": settings.MAX_RESEARCH_ITERATIONS,
    }
    _run_graph_stream(research, initial_state, thread_id=str(research.id))


def resume_research_workflow(
    research_id: str, decision: str, feedback: str = ""
) -> None:
    """Resume a paused LangGraph workflow after human-in-the-loop approval."""
    research = Research.objects.select_related("user").get(id=research_id)
    research.approval_feedback = feedback
    if decision == "rejected":
        research.status = "rejected"
        research.current_agent = "Rejected by Reviewer"
        research.save(
            update_fields=["approval_feedback", "status", "current_agent", "updated_at"]
        )
    else:
        research.status = "running"
        research.save(update_fields=["approval_feedback", "status", "updated_at"])

    resume_cmd = Command(resume={"decision": decision, "feedback": feedback})
    _run_graph_stream(research, resume_cmd, thread_id=str(research.id))


def regenerate_report_only(research_id: str, instructions: str = "") -> ResearchReport:
    """Re-run Report Generation Agent using already collected & verified evidence."""
    from .report_generator import run_report_generator_agent

    research = Research.objects.select_related("user").get(id=research_id)
    sources = [
        {
            "title": s.title,
            "url": s.url,
            "source_type": s.source_type,
            "extracted_content": s.extracted_content,
            "publication_date": s.publication_date,
            "metadata": s.metadata,
        }
        for s in research.sources.all()
    ]
    state = {
        "research_id": str(research.id),
        "user_query": research.research_topic,
        "description": research.description,
        "additional_instructions": instructions or research.additional_instructions,
        "approval_feedback": research.approval_feedback,
        "llm_provider": research.user.preferred_llm_provider or settings.LLM_PROVIDER,
        "research_plan": research.research_plan,
        "analysis_results": research.analysis_summary,
        "verification_results": research.verification_summary,
        "collected_sources": sources,
    }
    updates = run_report_generator_agent(state)
    _persist_intermediate_outputs(research, updates)
    return research.report

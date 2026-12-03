import logging
import sqlite3
import time
from pathlib import Path
from typing import Any, Callable, Dict, Literal, Optional

from django.conf import settings
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from .analyst import run_analyst_agent
from .fact_checker import run_fact_checker_agent
from .planner import run_planner_agent
from .report_generator import run_report_generator_agent
from .researcher import run_research_agent
from .state import ResearchState

logger = logging.getLogger(__name__)

# Lightweight in-process observer registry keyed by research_id (never stored in LangGraph state)
_EVENT_LISTENERS: Dict[str, Callable[[str, str, Dict[str, Any]], None]] = {}

NODE_TO_AGENT_NAME = {
    "planner": "Planner Agent",
    "researcher": "Research Agent",
    "analyst": "Analysis Agent",
    "fact_checker": "Fact-Checking Agent",
    "human_approval": "Human Approval",
    "report_generator": "Report Generation Agent",
}


def register_event_listener(
    research_id: str, listener: Callable[[str, str, Dict[str, Any]], None]
) -> None:
    _EVENT_LISTENERS[str(research_id)] = listener


def unregister_event_listener(research_id: str) -> None:
    _EVENT_LISTENERS.pop(str(research_id), None)


def _emit_event(research_id: str, event_type: str, payload: Dict[str, Any]) -> None:
    listener = _EVENT_LISTENERS.get(str(research_id))
    if listener:
        try:
            listener(research_id, event_type, payload)
        except Exception as exc:
            logger.warning("Event listener error for %s: %s", research_id, exc)


def _wrap_node(node_key: str, fn: Callable[[ResearchState], Dict[str, Any]]):
    agent_name = NODE_TO_AGENT_NAME[node_key]

    def wrapped(state: ResearchState) -> Dict[str, Any]:
        research_id = state["research_id"]
        _emit_event(
            research_id,
            "agent_started",
            {"agent_name": agent_name, "node": node_key, "iteration": state.get("iteration_count", 0)},
        )
        start_ts = time.perf_counter()
        try:
            updates = fn(state)
            elapsed = round(time.perf_counter() - start_ts, 3)
            _emit_event(
                research_id,
                "agent_completed",
                {
                    "agent_name": agent_name,
                    "node": node_key,
                    "execution_time": elapsed,
                    "updates": updates,
                },
            )
            return updates
        except Exception as exc:
            elapsed = round(time.perf_counter() - start_ts, 3)
            _emit_event(
                research_id,
                "agent_failed",
                {
                    "agent_name": agent_name,
                    "node": node_key,
                    "execution_time": elapsed,
                    "error": str(exc),
                },
            )
            raise

    return wrapped


def human_approval_node(state: ResearchState) -> Dict[str, Any]:
    """Pause the LangGraph workflow for human-in-the-loop review before report generation."""
    research_id = state["research_id"]
    _emit_event(
        research_id,
        "awaiting_approval",
        {
            "agent_name": "Human Approval",
            "sources_count": len(state.get("collected_sources") or []),
            "unsupported_claims": (state.get("verification_results") or {}).get("unsupported_claims", []),
        },
    )

    resume_payload = interrupt(
        {
            "research_id": research_id,
            "message": "Review collected sources, analysis, and fact-check results before report generation.",
            "sources_count": len(state.get("collected_sources") or []),
            "unsupported_claims": (state.get("verification_results") or {}).get("unsupported_claims", []),
        }
    )

    if isinstance(resume_payload, dict):
        decision = resume_payload.get("decision", "approved")
        feedback = resume_payload.get("feedback", "")
    else:
        decision = str(resume_payload or "approved")
        feedback = ""

    return {
        "current_agent": "Human Approval",
        "human_approval": decision,
        "approval_feedback": feedback,
    }


def route_after_fact_check(
    state: ResearchState,
) -> Literal["researcher", "human_approval"]:
    verification = state.get("verification_results") or {}
    evidence_sufficient = bool(verification.get("evidence_sufficient", True))
    iteration_count = int(state.get("iteration_count", 1))
    max_iterations = int(state.get("max_iterations", settings.MAX_RESEARCH_ITERATIONS))

    if (not evidence_sufficient) and iteration_count < max_iterations:
        logger.info(
            "Fact-Checker requested more research (iteration %s/%s)",
            iteration_count,
            max_iterations,
        )
        return "researcher"
    return "human_approval"


def route_after_human_approval(
    state: ResearchState,
) -> Literal["report_generator", "researcher", "__end__"]:
    decision = (state.get("human_approval") or "approved").lower()
    iteration_count = int(state.get("iteration_count", 1))
    max_iterations = int(state.get("max_iterations", settings.MAX_RESEARCH_ITERATIONS))

    if decision == "rejected":
        return "__end__"
    if decision == "request_more_research" and iteration_count < max_iterations + 2:
        return "researcher"
    return "report_generator"


def get_checkpointer(db_path: Optional[Path] = None) -> SqliteSaver:
    target = Path(db_path or settings.LANGGRAPH_CHECKPOINT_DB)
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target), check_same_thread=False)
    saver = SqliteSaver(conn)
    saver.setup()
    return saver


def build_research_graph(checkpointer=None):
    """Build and compile the multi-agent LangGraph StateGraph."""
    builder = StateGraph(ResearchState)

    builder.add_node("planner", _wrap_node("planner", run_planner_agent))
    builder.add_node("researcher", _wrap_node("researcher", run_research_agent))
    builder.add_node("analyst", _wrap_node("analyst", run_analyst_agent))
    builder.add_node("fact_checker", _wrap_node("fact_checker", run_fact_checker_agent))
    builder.add_node("human_approval", human_approval_node)
    builder.add_node("report_generator", _wrap_node("report_generator", run_report_generator_agent))

    builder.add_edge(START, "planner")
    builder.add_edge("planner", "researcher")
    builder.add_edge("researcher", "analyst")
    builder.add_edge("analyst", "fact_checker")
    builder.add_conditional_edges(
        "fact_checker",
        route_after_fact_check,
        {
            "researcher": "researcher",
            "human_approval": "human_approval",
        },
    )
    builder.add_conditional_edges(
        "human_approval",
        route_after_human_approval,
        {
            "report_generator": "report_generator",
            "researcher": "researcher",
            "__end__": END,
        },
    )
    builder.add_edge("report_generator", END)

    active_checkpointer = checkpointer or get_checkpointer()
    return builder.compile(checkpointer=active_checkpointer)

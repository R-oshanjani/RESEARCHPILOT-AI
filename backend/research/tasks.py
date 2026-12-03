import logging
from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=1)
def run_research_workflow_task(self, research_id: str):
    """Background Celery task to execute the LangGraph multi-agent research pipeline."""
    from agents.services import start_research_workflow

    logger.info("Celery starting research workflow for %s", research_id)
    start_research_workflow(research_id)
    return {"research_id": research_id, "status": "processed"}


@shared_task(bind=True, max_retries=1)
def resume_research_workflow_task(
    self, research_id: str, decision: str, feedback: str = ""
):
    """Background Celery task to resume LangGraph after human approval."""
    from agents.services import resume_research_workflow

    logger.info(
        "Celery resuming research workflow for %s with decision=%s",
        research_id,
        decision,
    )
    resume_research_workflow(research_id, decision=decision, feedback=feedback)
    return {"research_id": research_id, "decision": decision}

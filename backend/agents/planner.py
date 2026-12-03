import logging
from typing import Any, Dict, List
from pydantic import BaseModel, Field

from .llm import get_llm, invoke_structured_llm
from .state import ResearchState

logger = logging.getLogger(__name__)


class PlannedTask(BaseModel):
    task_name: str = Field(..., description="Short imperative name of the research task")
    description: str = Field(..., description="What this task investigates or produces")
    assigned_agent: str = Field(
        ...,
        description="One of: Planner Agent, Research Agent, Analysis Agent, Fact-Checking Agent, Report Generation Agent",
    )


class ResearchPlanOutput(BaseModel):
    objective: str = Field(..., description="Clear statement of the research objective")
    key_areas: List[str] = Field(..., description="Core sub-topics or dimensions to investigate")
    research_questions: List[str] = Field(..., description="Specific focused questions to answer")
    search_queries: List[str] = Field(..., description="Targeted web search queries")
    planned_tasks: List[PlannedTask] = Field(..., description="Ordered agent task breakdown")
    methodology_notes: str = Field(..., description="Brief plan of how sources and claims will be evaluated")


DEPTH_COUNTS = {
    "basic": 3,
    "standard": 5,
    "deep": 7,
}


def run_planner_agent(state: ResearchState) -> Dict[str, Any]:
    """Agent 1: Understand the research topic and create a structured research plan."""
    query = state.get("user_query", "").strip()
    description = state.get("description", "").strip()
    depth = state.get("research_depth", "standard").lower()
    additional = state.get("additional_instructions", "").strip()
    target_count = DEPTH_COUNTS.get(depth, 5)

    logger.info("Planner Agent running for research %s (depth=%s)", state.get("research_id"), depth)

    llm = get_llm(state.get("llm_provider"), temperature=0.2)
    system_prompt = (
        "You are the Planner Agent in an autonomous multi-agent AI research system. "
        "Your responsibility is to analyze the user's research topic, decompose it into concrete, "
        "non-overlapping research questions, design targeted web search queries, and lay out an "
        "execution plan across specialized agents (Planner Agent, Research Agent, Analysis Agent, "
        "Fact-Checking Agent, Report Generation Agent)."
    )
    user_prompt = (
        f"Research Topic: {query}\n"
        f"Description: {description or 'N/A'}\n"
        f"Research Depth: {depth} (generate approximately {target_count} focused research questions and {target_count} search queries)\n"
        f"Maximum Sources Budget: {state.get('maximum_sources', 8)}\n"
        f"Additional Instructions: {additional or 'None'}\n\n"
        "Create a thorough, structured research plan."
    )

    plan = invoke_structured_llm(llm, ResearchPlanOutput, system_prompt, user_prompt)
    plan_dict = plan.model_dump()

    return {
        "current_agent": "Planner Agent",
        "research_plan": plan_dict,
        "research_questions": plan.research_questions,
        "search_queries": plan.search_queries,
    }

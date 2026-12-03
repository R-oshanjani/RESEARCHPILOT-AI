from typing import Any, Dict, List, TypedDict


class ResearchState(TypedDict, total=False):
    """Shared typed state passed across the LangGraph multi-agent research workflow."""

    research_id: str
    user_query: str
    description: str
    research_depth: str
    maximum_sources: int
    additional_instructions: str
    llm_provider: str
    research_plan: Dict[str, Any]
    research_questions: List[str]
    search_queries: List[str]
    collected_sources: List[Dict[str, Any]]
    extracted_documents: List[Dict[str, Any]]
    analysis_results: Dict[str, Any]
    factual_claims: List[Dict[str, Any]]
    verification_results: Dict[str, Any]
    human_approval: str
    approval_feedback: str
    final_report: Dict[str, Any]
    current_agent: str
    errors: List[str]
    iteration_count: int
    max_iterations: int

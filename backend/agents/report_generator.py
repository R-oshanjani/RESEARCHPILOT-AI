import json
import logging
from typing import Any, Dict, List
from pydantic import BaseModel, Field

from .llm import get_llm, invoke_structured_llm
from .state import ResearchState

logger = logging.getLogger(__name__)


class FindingSection(BaseModel):
    heading: str
    summary: str
    evidence_points: List[str] = Field(default_factory=list)
    source_urls: List[str] = Field(default_factory=list)


class ReferenceItem(BaseModel):
    index: int
    title: str
    url: str
    source_type: str = "web"
    publication_date: str = ""


class FinalReportOutput(BaseModel):
    title: str
    executive_summary: str
    introduction: str
    methodology: str
    findings: List[FindingSection] = Field(default_factory=list)
    analysis: str
    key_insights: List[str] = Field(default_factory=list)
    advantages: List[str] = Field(default_factory=list)
    challenges: List[str] = Field(default_factory=list)
    future_opportunities: List[str] = Field(default_factory=list)
    conclusion: str
    limitations: str
    references: List[ReferenceItem] = Field(default_factory=list)


def run_report_generator_agent(state: ResearchState) -> Dict[str, Any]:
    """Agent 5: Synthesize verified research into a comprehensive structured report."""
    sources = state.get("collected_sources") or []
    analysis = state.get("analysis_results") or {}
    verification = state.get("verification_results") or {}
    plan = state.get("research_plan") or {}

    logger.info("Report Generation Agent running for research %s", state.get("research_id"))

    source_map = {s["url"]: s for s in sources if s.get("url")}
    valid_urls = list(source_map.keys())

    llm = get_llm(state.get("llm_provider"), temperature=0.25)
    system_prompt = (
        "You are the Report Generation Agent for ResearchPilot AI. "
        "Write an executive-grade, well-structured research report grounded strictly in the verified "
        "findings and analysis. Explicitly reflect unsupported claims or conflicting evidence in the "
        "limitations section. NEVER invent or alter URLs; cite ONLY URLs present in the Verified Source Catalog."
    )
    user_prompt = (
        f"Research Topic: {state.get('user_query', '')}\n"
        f"Description: {state.get('description', '')}\n"
        f"Additional Instructions: {state.get('additional_instructions', '')}\n"
        f"Human Reviewer Feedback: {state.get('approval_feedback', '')}\n\n"
        f"Research Plan:\n{json.dumps(plan, ensure_ascii=False)[:3500]}\n\n"
        f"Analysis Results:\n{json.dumps(analysis, ensure_ascii=False)[:7000]}\n\n"
        f"Fact-Checking Verification:\n{json.dumps(verification, ensure_ascii=False)[:5000]}\n\n"
        f"Verified Source Catalog:\n"
        + "\n".join(
            f"[{idx + 1}] {s.get('title', 'Source')} | {s.get('url')} | {s.get('source_type', 'web')} | {s.get('publication_date', '')}"
            for idx, s in enumerate(sources)
        )
    )

    report = invoke_structured_llm(llm, FinalReportOutput, system_prompt, user_prompt)
    report_dict = report.model_dump()

    # Enforce strict citation grounding against collected_sources
    valid_url_set = set(valid_urls)
    for section in report_dict.get("findings", []):
        section["source_urls"] = [u for u in section.get("source_urls", []) if u in valid_url_set]

    canonical_refs: List[Dict[str, Any]] = []
    for idx, src in enumerate(sources, start=1):
        canonical_refs.append(
            {
                "index": idx,
                "title": src.get("title", src.get("url", "Source")),
                "url": src.get("url", ""),
                "source_type": src.get("source_type", "web"),
                "publication_date": src.get("publication_date", ""),
            }
        )
    report_dict["references"] = canonical_refs

    return {
        "current_agent": "Report Generation Agent",
        "final_report": report_dict,
    }

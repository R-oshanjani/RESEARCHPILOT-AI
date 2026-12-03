import logging
from typing import Any, Dict, List

from .rag import ResearchVectorStore
from .state import ResearchState
from .tools import canonicalize_url, fetch_and_clean_webpage, tavily_search

logger = logging.getLogger(__name__)


def run_research_agent(state: ResearchState) -> Dict[str, Any]:
    """
    Agent 2: Collect web information via Tavily Search API, extract & clean content,
    deduplicate URLs, and index chunks into FAISS for grounded RAG.
    """
    research_id = state["research_id"]
    max_sources = int(state.get("maximum_sources", 8))
    depth = state.get("research_depth", "standard").lower()
    search_depth = "advanced" if depth in ("standard", "deep") else "basic"

    existing_sources: List[Dict[str, Any]] = list(state.get("collected_sources") or [])
    existing_docs: List[Dict[str, Any]] = list(state.get("extracted_documents") or [])
    seen_urls = {canonicalize_url(s["url"]) for s in existing_sources if s.get("url")}

    verification = state.get("verification_results") or {}
    follow_ups = verification.get("follow_up_queries") or []
    approval_feedback = (state.get("approval_feedback") or "").strip()

    if state.get("iteration_count", 0) > 0 and (follow_ups or approval_feedback):
        queries = list(follow_ups)
        if approval_feedback:
            queries.append(f"{state.get('user_query', '')} {approval_feedback}".strip())
    else:
        queries = list(state.get("search_queries") or [state.get("user_query", "")])

    queries = [q.strip() for q in queries if q and q.strip()]
    if not queries:
        queries = [state.get("user_query", "")]

    per_query_limit = max(2, min(5, max_sources))
    new_sources: List[Dict[str, Any]] = []
    new_docs: List[Dict[str, Any]] = []
    errors: List[str] = list(state.get("errors") or [])

    logger.info(
        "Research Agent running for research %s with %d queries (current sources=%d, max=%d)",
        research_id,
        len(queries),
        len(existing_sources),
        max_sources,
    )

    for query in queries:
        if len(existing_sources) + len(new_sources) >= max_sources:
            break
        try:
            results = tavily_search(query, max_results=per_query_limit, search_depth=search_depth)
        except Exception as exc:
            msg = f"Search error for query '{query}': {exc}"
            logger.warning(msg)
            errors.append(msg)
            continue

        for item in results:
            if len(existing_sources) + len(new_sources) >= max_sources:
                break
            canon_url = canonicalize_url(item["url"])
            if canon_url in seen_urls:
                continue
            seen_urls.add(canon_url)

            content = item.get("raw_content") or item.get("snippet") or ""
            title = item.get("title") or canon_url
            pub_date = item.get("publication_date") or ""

            # Enrich short snippets by fetching and cleaning the webpage directly
            if len(content) < 500:
                try:
                    fetched = fetch_and_clean_webpage(item.get("raw_url") or canon_url)
                    if fetched.get("content") and len(fetched["content"]) > len(content):
                        content = fetched["content"]
                    if fetched.get("title") and not item.get("title"):
                        title = fetched["title"]
                    if fetched.get("publication_date") and not pub_date:
                        pub_date = fetched["publication_date"]
                except Exception as exc:
                    logger.debug("Webpage fetch skipped/failed for %s: %s", canon_url, exc)

            if not content.strip():
                continue

            source_record = {
                "title": title[:480],
                "url": canon_url,
                "source_type": item.get("source_type", "web"),
                "extracted_content": content,
                "publication_date": pub_date,
                "metadata": {
                    "query": query,
                    "relevance_score": item.get("score", 0.0),
                    "content_length": len(content),
                },
            }
            new_sources.append(source_record)
            new_docs.append(
                {
                    "title": source_record["title"],
                    "url": canon_url,
                    "source_type": source_record["source_type"],
                    "publication_date": pub_date,
                    "content": content,
                }
            )

    all_sources = existing_sources + new_sources
    all_docs = existing_docs + new_docs

    if new_docs:
        vector_store = ResearchVectorStore(research_id)
        vector_store.index_documents(new_docs)

    if not all_sources:
        errors.append("No readable web sources could be collected for this topic.")

    return {
        "current_agent": "Research Agent",
        "collected_sources": all_sources,
        "extracted_documents": all_docs,
        "errors": errors,
        "iteration_count": int(state.get("iteration_count", 0)) + 1,
    }

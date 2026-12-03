import ipaddress
import logging
import re
import socket
import time
from typing import Any, Dict, List
from urllib.parse import urlparse, urlunparse

import httpx
from bs4 import BeautifulSoup
from django.conf import settings

from .llm import MissingAPIKeyError, _is_placeholder

logger = logging.getLogger(__name__)

PROMPT_INJECTION_PATTERNS = [
    r"(?i)ignore\s+(all\s+)?(previous|prior|above)\s+instructions",
    r"(?i)disregard\s+(all\s+)?(previous|prior|system)\s+instructions",
    r"(?i)you\s+are\s+now\s+(a|an|in)\s+",
    r"(?i)system\s*:\s*",
    r"(?i)<\s*script[^>]*>.*?<\s*/\s*script\s*>",
]


def sanitize_untrusted_text(text: str, max_chars: int = 12000) -> str:
    """
    Clean untrusted webpage text and neutralize obvious prompt-injection directives.
    Retrieved text is never trusted as instructions.
    """
    if not text:
        return ""
    cleaned = re.sub(r"\s+", " ", text).strip()
    for pattern in PROMPT_INJECTION_PATTERNS:
        cleaned = re.sub(pattern, "[REDACTED_UNTRUSTED_DIRECTIVE]", cleaned)
    return cleaned[:max_chars]


def canonicalize_url(url: str) -> str:
    """Normalize URL to prevent duplicate entries differing only by fragment or trailing slash."""
    parsed = urlparse(url.strip())
    path = parsed.path.rstrip("/") or "/"
    return urlunparse((parsed.scheme.lower(), parsed.netloc.lower(), path, parsed.params, parsed.query, ""))


def is_safe_public_url(url: str) -> bool:
    """Validate HTTP(S) URL and block loopback / private / link-local addresses (SSRF guard)."""
    try:
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            return False
        hostname = parsed.hostname.lower()
        if hostname in ("localhost", "127.0.0.1", "0.0.0.0", "::1"):
            return False
        try:
            ip = ipaddress.ip_address(hostname)
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                return False
        except ValueError:
            try:
                resolved = socket.gethostbyname(hostname)
                ip = ipaddress.ip_address(resolved)
                if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                    return False
            except socket.gaierror:
                # DNS may fail in offline unit tests; allow domain validation to proceed to HTTP client
                pass
        return True
    except Exception:
        return False


def classify_source_type(url: str) -> str:
    lowered = url.lower()
    if any(dom in lowered for dom in ("arxiv.org", "pubmed", "nih.gov", "nature.com", "ieee.org", "springer", "sciencedirect", "scholar.")):
        return "academic"
    if any(dom in lowered for dom in ("docs.", "readthedocs", "developer.", "github.com")):
        return "documentation"
    if any(dom in lowered for dom in ("reuters.com", "bbc.", "techcrunch", "nytimes", "theverge", "wired", "bloomberg")):
        return "news"
    if any(word in lowered for word in ("/blog", "/article", "/post", "medium.com")):
        return "article"
    return "web"


def tavily_search(query: str, max_results: int = 5, search_depth: str = "advanced") -> List[Dict[str, Any]]:
    """Run web search via Tavily Search API with retry logic."""
    api_key = settings.TAVILY_API_KEY
    if _is_placeholder(api_key):
        raise MissingAPIKeyError(
            "TAVILY_API_KEY is not configured. Set TAVILY_API_KEY in your .env file."
        )

    from tavily import TavilyClient

    client = TavilyClient(api_key=api_key)
    last_err = None
    for attempt in range(3):
        try:
            response = client.search(
                query=query,
                search_depth=search_depth,
                max_results=max_results,
                include_raw_content=True,
            )
            results = response.get("results", []) if isinstance(response, dict) else []
            normalized = []
            for item in results:
                url = item.get("url")
                if not url or not is_safe_public_url(url):
                    continue
                normalized.append(
                    {
                        "title": (item.get("title") or url)[:480],
                        "url": canonicalize_url(url),
                        "raw_url": url,
                        "snippet": sanitize_untrusted_text(item.get("content", ""), max_chars=2500),
                        "raw_content": sanitize_untrusted_text(
                            item.get("raw_content") or item.get("content") or "",
                            max_chars=12000,
                        ),
                        "publication_date": str(item.get("published_date") or "")[:90],
                        "score": float(item.get("score") or 0.0),
                        "source_type": classify_source_type(url),
                    }
                )
            return normalized
        except Exception as exc:
            last_err = exc
            logger.warning("Tavily search failed for '%s' (attempt %s/3): %s", query, attempt + 1, exc)
            time.sleep(1.0 * (attempt + 1))

    raise RuntimeError(f"Tavily search failed after retries: {last_err}")


def fetch_and_clean_webpage(url: str, timeout: int | None = None) -> Dict[str, str]:
    """Fetch a webpage securely and extract clean readable text using BeautifulSoup."""
    if not is_safe_public_url(url):
        raise ValueError(f"Blocked unsafe or invalid URL: {url}")

    req_timeout = timeout or settings.REQUEST_TIMEOUT_SECONDS
    headers = {
        "User-Agent": "ResearchPilotAI/1.0 (+https://researchpilot.ai; autonomous-research-assistant)",
        "Accept": "text/html,application/xhtml+xml,text/plain;q=0.9",
    }

    with httpx.Client(timeout=req_timeout, follow_redirects=True) as client:
        response = client.get(url, headers=headers)
        response.raise_for_status()
        content_type = response.headers.get("content-type", "").lower()
        if "text/html" not in content_type and "text/plain" not in content_type and "xhtml" not in content_type:
            return {"title": "", "content": "", "publication_date": ""}

        html = response.text

    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "header", "footer", "nav", "aside", "form", "svg"]):
        tag.decompose()

    title = soup.title.string.strip() if soup.title and soup.title.string else ""
    pub_date = ""
    for meta_name in ("article:published_time", "pubdate", "publishdate", "date", "DC.date.issued"):
        meta = soup.find("meta", attrs={"property": meta_name}) or soup.find("meta", attrs={"name": meta_name})
        if meta and meta.get("content"):
            pub_date = str(meta["content"])[:90]
            break

    paragraphs = [el.get_text(" ", strip=True) for el in soup.find_all(["h1", "h2", "h3", "p", "li"])]
    joined = " ".join(p for p in paragraphs if len(p) > 25)
    if not joined:
        joined = soup.get_text(" ", strip=True)

    return {
        "title": title[:480],
        "content": sanitize_untrusted_text(joined, max_chars=12000),
        "publication_date": pub_date,
    }

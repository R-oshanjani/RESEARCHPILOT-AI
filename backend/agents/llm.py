import json
import logging
import re
from typing import Type, TypeVar
from django.conf import settings
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)


class MissingAPIKeyError(RuntimeError):
    """Raised when a required LLM or Search API key is not configured."""


def _is_placeholder(val: str) -> bool:
    if not val:
        return True
    lowered = val.strip().lower()
    return lowered.startswith("your-") or lowered in ("changeme", "none", "null")


def get_llm(provider: str | None = None, temperature: float = 0.2):
    """Instantiate the configured LangChain chat model (OpenAI or Gemini)."""
    chosen = (provider or settings.LLM_PROVIDER or "openai").strip().lower()

    if chosen == "gemini":
        api_key = settings.GOOGLE_API_KEY
        if _is_placeholder(api_key):
            raise MissingAPIKeyError(
                "GOOGLE_API_KEY is not configured. Set GOOGLE_API_KEY in your .env file."
            )
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=settings.GEMINI_MODEL,
            google_api_key=api_key,
            temperature=temperature,
        )

    api_key = settings.OPENAI_API_KEY
    if _is_placeholder(api_key):
        raise MissingAPIKeyError(
            "OPENAI_API_KEY is not configured. Set OPENAI_API_KEY in your .env file."
        )
    from langchain_openai import ChatOpenAI

    kwargs = {
        "model": settings.OPENAI_MODEL,
        "api_key": api_key,
        "temperature": temperature,
    }
    if getattr(settings, "OPENAI_BASE_URL", ""):
        kwargs["base_url"] = settings.OPENAI_BASE_URL
    return ChatOpenAI(**kwargs)


def _extract_json_block(text: str) -> str:
    """Extract JSON payload from markdown fences or raw model text."""
    fenced = re.search(r"```(?:json)?\s*([\s\S]*?)```", text, re.IGNORECASE)
    if fenced:
        return fenced.group(1).strip()
    start_obj = text.find("{")
    end_obj = text.rfind("}")
    if start_obj != -1 and end_obj != -1 and end_obj > start_obj:
        return text[start_obj : end_obj + 1]
    return text.strip()


def invoke_structured_llm(
    llm,
    schema_cls: Type[T],
    system_prompt: str,
    user_prompt: str,
    max_retries: int = 2,
) -> T:
    """
    Invoke an LLM and validate output against a Pydantic model.
    Uses with_structured_output when supported, falling back to JSON parsing with retries.
    """
    last_error = None
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_prompt),
    ]

    for attempt in range(max_retries + 1):
        try:
            structured_llm = llm.with_structured_output(schema_cls)
            result = structured_llm.invoke(messages)
            if isinstance(result, schema_cls):
                return result
            if isinstance(result, dict):
                return schema_cls.model_validate(result)
        except Exception as exc:
            last_error = exc
            logger.warning(
                "Structured output attempt %s/%s failed (%s); trying raw JSON fallback.",
                attempt + 1,
                max_retries + 1,
                exc,
            )
            try:
                schema_hint = json.dumps(schema_cls.model_json_schema(), indent=2)
                fallback_messages = [
                    SystemMessage(
                        content=(
                            f"{system_prompt}\n\n"
                            "Return ONLY valid JSON matching this JSON schema:\n"
                            f"{schema_hint}"
                        )
                    ),
                    HumanMessage(content=user_prompt),
                ]
                raw_response = llm.invoke(fallback_messages)
                content = getattr(raw_response, "content", str(raw_response))
                if isinstance(content, list):
                    content = " ".join(str(part) for part in content)
                parsed = json.loads(_extract_json_block(content))
                return schema_cls.model_validate(parsed)
            except Exception as fallback_exc:
                last_error = fallback_exc
                logger.warning("JSON fallback failed on attempt %s: %s", attempt + 1, fallback_exc)

    raise RuntimeError(f"LLM failed to produce valid {schema_cls.__name__}: {last_error}")

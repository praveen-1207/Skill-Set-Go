"""
Shared CrewAI LLM configuration.

Every agent asks `is_llm_configured()` before running and falls back to the
underlying deterministic `services/` function if no key is set. This keeps
the product fully functional (Phases 1-3 behavior) even before a Gemini key
is added — the LLM only adds interpretive nuance on top, per Rule 29
(business-critical logic stays in code; the LLM augments, never replaces it).
"""

from crewai import LLM

from app.config import get_settings

settings = get_settings()


def is_llm_configured() -> bool:
    return bool(settings.GEMINI_API_KEY)


def get_llm() -> LLM:
    """
    CrewAI's LLM wrapper, configured for Gemini via LiteLLM's
    `gemini/<model>` routing convention. Raises if called without a key —
    callers must check `is_llm_configured()` first.
    """
    if not is_llm_configured():
        raise RuntimeError("GEMINI_API_KEY is not set; cannot construct an LLM-backed agent.")
    return LLM(model="gemini/gemini-2.0-flash", api_key=settings.GEMINI_API_KEY, temperature=0.3)

"""
LLM Observer — Standalone observability for LLM pipelines.

Usage:
    from llm_observer import Observer, observe, span, record_anthropic_call

    observer = Observer(sinks=[...])
    observer.start_run(mode="daily")

    @observe(provider="ollama", operation="categorize")
    async def categorize(text, model="gemma3:1b"):
        ...

    async with span("analysis"):
        record_anthropic_call(response, model="claude-sonnet-4", iteration=1)

    summary = observer.finish_run()
"""

from ._types import LLMEvent, SpanData, RunSummary, OutputType, ErrorCategory, ProviderStats
from ._observer import Observer, get_observer, get_current_span, get_current_run_id, set_pending_tokens
from ._span import span
from ._decorators import observe, record_anthropic_call
from .config import ObserverConfig

__all__ = [
    "Observer",
    "ObserverConfig",
    "observe",
    "span",
    "record_anthropic_call",
    "get_observer",
    "get_current_span",
    "get_current_run_id",
    "set_pending_tokens",
    "LLMEvent",
    "SpanData",
    "RunSummary",
    "ProviderStats",
    "OutputType",
    "ErrorCategory",
]

__version__ = "0.1.0"

"""Core Observer: lifecycle management, sink dispatch, ContextVar tracking."""

from __future__ import annotations

import logging
import uuid
from contextvars import ContextVar
from datetime import datetime, timezone
from time import monotonic
from typing import Any, TYPE_CHECKING

from ._pipeline import resolve_pipeline_id, resolve_pipeline_version
from ._types import LLMEvent, SpanData, RunSummary

if TYPE_CHECKING:
    from .sinks import Sink

logger = logging.getLogger(__name__)

_active_observer: ContextVar[Observer | None] = ContextVar("_active_observer", default=None)
_current_span: ContextVar[SpanData | None] = ContextVar("_current_span", default=None)
_current_run_id: ContextVar[str] = ContextVar("_current_run_id", default="")
_pending_tokens: ContextVar[dict[str, int] | None] = ContextVar("_pending_tokens", default=None)


def get_observer() -> Observer | None:
    """Get the currently active observer, if any."""
    return _active_observer.get()


def get_current_span() -> SpanData | None:
    """Get the currently active span, if any."""
    return _current_span.get()


def get_current_run_id() -> str:
    """Get the current run ID."""
    return _current_run_id.get()


def set_pending_tokens(input_tokens: int = 0, output_tokens: int = 0) -> None:
    """
    Set token counts for the current in-flight LLM call.
    Call this inside an @observe-decorated function to inject provider-specific
    token counts (e.g. Ollama's prompt_eval_count / eval_count).
    The @observe decorator picks these up before recording the event.
    """
    _pending_tokens.set({"input_tokens": input_tokens, "output_tokens": output_tokens})


def consume_pending_tokens() -> dict[str, int] | None:
    """Consume and return any pending token counts (used by @observe decorator)."""
    tokens = _pending_tokens.get()
    if tokens is not None:
        _pending_tokens.set(None)
    return tokens


class Observer:
    """Central observer that manages run lifecycle and dispatches events to sinks."""

    def __init__(
        self,
        sinks: list[Sink] | None = None,
        pipeline_id: str | None = None,
        pipeline_version: str | None = None,
        capture_content: bool = True,
        content_max_length: int = 2000,
    ):
        self.sinks: list[Sink] = sinks or []
        self.pipeline_id = resolve_pipeline_id(pipeline_id)
        self.pipeline_version = pipeline_version or resolve_pipeline_version()
        self.capture_content = capture_content
        self.content_max_length = content_max_length
        self._events: list[LLMEvent] = []
        self._spans: list[SpanData] = []
        self._run_id = ""
        self._run_mode = ""
        self._run_started_mono = 0.0
        self._run_started_at = ""
        self._token: Any = None

    @classmethod
    def from_config(cls, config: Any) -> Observer:
        """Build an Observer with sinks derived from an ObserverConfig."""
        from .config import ObserverConfig
        from .sinks.jsonl import JsonlFileSink
        from .sinks.console import ConsoleSink

        if not isinstance(config, ObserverConfig):
            config = ObserverConfig.from_dict(config) if isinstance(config, dict) else ObserverConfig()

        sinks: list[Sink] = []

        # JSONL sink (always on if dir is set)
        if config.jsonl_dir:
            sinks.append(JsonlFileSink(directory=config.jsonl_dir))

        # Console sink
        if config.console:
            sinks.append(ConsoleSink(verbose=config.console_verbose))

        # Supabase sink
        if config.supabase_url and config.supabase_key:
            from .sinks.supabase import SupabaseSink
            sinks.append(SupabaseSink(
                url=config.supabase_url,
                key=config.supabase_key,
                events_table=config.supabase_events_table,
                summaries_table=config.supabase_summaries_table,
            ))

        # Hub sink
        if config.hub_url:
            from .sinks.http import HttpSink
            sinks.append(HttpSink(hub_url=config.hub_url))

        return cls(
            sinks=sinks,
            pipeline_id=config.pipeline_id,
            capture_content=config.capture_content,
            content_max_length=config.content_max_length,
        )

    def start_run(self, mode: str = "", metadata: dict[str, Any] | None = None) -> str:
        """Start a new observation run. Returns the run_id."""
        self._run_id = uuid.uuid4().hex[:16]
        self._run_mode = mode
        self._run_started_mono = monotonic()
        self._run_started_at = datetime.now(timezone.utc).isoformat()
        self._events = []
        self._spans = []

        # Set ContextVars
        self._token = _active_observer.set(self)
        _current_run_id.set(self._run_id)

        logger.info(
            "Observer run started: run_id=%s pipeline=%s mode=%s",
            self._run_id, self.pipeline_id, mode,
        )
        return self._run_id

    def record(self, event: LLMEvent) -> None:
        """Record an LLM event, stamping run_id and pipeline_id."""
        if not self._run_id:
            return

        # Stamp identity
        event.run_id = event.run_id or self._run_id
        event.pipeline_id = event.pipeline_id or self.pipeline_id
        event.pipeline_version = event.pipeline_version or self.pipeline_version

        # Stamp span
        current_span = _current_span.get()
        if current_span and not event.span_id:
            event.span_id = current_span.span_id
            event.parent_span_id = current_span.parent_span_id

        self._events.append(event)

        # Dispatch to sinks (fire-and-forget)
        for sink in self.sinks:
            try:
                sink.emit(event)
            except Exception as exc:
                logger.warning("Sink %s.emit() failed: %s", type(sink).__name__, exc)

    def record_span(self, span: SpanData) -> None:
        """Record a completed span."""
        span.run_id = span.run_id or self._run_id
        self._spans.append(span)

    def finish_run(self) -> RunSummary:
        """Finish the current run and return an aggregated summary."""
        from ._aggregator import compute_summary

        summary = compute_summary(
            events=self._events,
            spans=self._spans,
            run_id=self._run_id,
            mode=self._run_mode,
            pipeline_id=self.pipeline_id,
            pipeline_version=self.pipeline_version,
            started_at=self._run_started_at,
            started_at_mono=self._run_started_mono,
        )

        # Dispatch to sinks
        for sink in self.sinks:
            try:
                sink.on_run_complete(summary)
            except Exception as exc:
                logger.warning("Sink %s.on_run_complete() failed: %s", type(sink).__name__, exc)

        # Reset ContextVars
        if self._token is not None:
            _active_observer.set(None)
            self._token = None
        _current_run_id.set("")

        logger.info(
            "Observer run finished: run_id=%s calls=%d cost=$%.4f",
            self._run_id, summary.total_calls, summary.total_cost_usd,
        )

        return summary

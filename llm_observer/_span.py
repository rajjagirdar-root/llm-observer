"""Span context manager for grouping LLM calls."""

from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime, timezone
from time import monotonic
from typing import Any, AsyncIterator

from ._observer import get_observer, _current_span
from ._types import SpanData


@asynccontextmanager
async def span(name: str, **metadata: Any) -> AsyncIterator[SpanData]:
    """
    Async context manager for creating observation spans.

    Usage:
        async with span("phase1_collection"):
            await collect(...)

    No-op when no observer is active.
    """
    observer = get_observer()

    if observer is None:
        # No-op: yield a dummy span
        yield SpanData(name=name)
        return

    parent = _current_span.get()
    span_data = SpanData(
        name=name,
        run_id=observer._run_id,
        parent_span_id=parent.span_id if parent else "",
        started_at=datetime.now(timezone.utc).isoformat(),
        metadata=dict(metadata),
    )

    token = _current_span.set(span_data)
    start = monotonic()
    try:
        yield span_data
    finally:
        span_data.ended_at = datetime.now(timezone.utc).isoformat()
        span_data.latency_ms = (monotonic() - start) * 1000
        _current_span.set(parent)  # Restore parent
        observer.record_span(span_data)

"""Sink protocol and exports."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from .._types import LLMEvent, RunSummary


@runtime_checkable
class Sink(Protocol):
    """Protocol that all sinks implement."""

    def emit(self, event: LLMEvent) -> None:
        """Receive a single LLM event."""
        ...

    def on_run_complete(self, summary: RunSummary) -> None:
        """Receive the end-of-run summary."""
        ...


__all__ = ["Sink"]

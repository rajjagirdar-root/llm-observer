"""Core types for LLM observability."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Any


class OutputType(str, Enum):
    JSON = "json"
    TEXT = "text"
    TOOL_USE = "tool_use"
    ERROR = "error"
    EMPTY = "empty"


class ErrorCategory(str, Enum):
    NONE = "none"
    RATE_LIMIT = "rate_limit"
    TIMEOUT = "timeout"
    AUTH = "auth"
    INVALID_REQUEST = "invalid_request"
    SERVER_ERROR = "server_error"
    CONNECTION = "connection"
    PARSE = "parse"
    UNKNOWN = "unknown"


@dataclass(slots=True)
class LLMEvent:
    """A single LLM call event."""

    # Identity
    event_id: str = field(default_factory=lambda: uuid.uuid4().hex[:16])
    run_id: str = ""
    span_id: str = ""
    parent_span_id: str = ""
    pipeline_id: str = ""
    pipeline_version: str = ""

    # Call
    provider: str = ""
    model: str = ""
    operation: str = ""
    iteration: int = 0

    # Timing
    started_at: str = ""
    ended_at: str = ""
    latency_ms: float = 0.0

    # Tokens
    input_tokens: int = 0
    output_tokens: int = 0
    estimated_cost_usd: float = 0.0

    # Result
    success: bool = True
    output_type: OutputType = OutputType.TEXT
    error_category: ErrorCategory = ErrorCategory.NONE
    error_message: str = ""

    # Retries
    attempt: int = 1
    max_retries: int = 0

    # Input / Output content (truncated previews for tracing)
    input_preview: str = ""
    output_preview: str = ""

    # Output analysis
    output_hash: str = ""
    structure_hash: str = ""
    output_stats: dict[str, Any] = field(default_factory=dict)

    # Extensibility
    prompt_version: str = ""
    quality_score: float | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["output_type"] = self.output_type.value
        d["error_category"] = self.error_category.value
        return d


@dataclass(slots=True)
class SpanData:
    """A logical grouping of LLM calls."""

    span_id: str = field(default_factory=lambda: uuid.uuid4().hex[:16])
    run_id: str = ""
    parent_span_id: str = ""
    name: str = ""
    started_at: str = ""
    ended_at: str = ""
    latency_ms: float = 0.0
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class ProviderStats:
    """Per-provider aggregated statistics."""

    provider: str = ""
    call_count: int = 0
    total_input_tokens: int = 0
    total_output_tokens: int = 0
    total_cost_usd: float = 0.0
    avg_latency_ms: float = 0.0
    p95_latency_ms: float = 0.0
    error_count: int = 0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class RunSummary:
    """End-of-run aggregated summary."""

    run_id: str = ""
    pipeline_id: str = ""
    pipeline_version: str = ""
    mode: str = ""
    started_at: str = ""
    ended_at: str = ""
    total_latency_ms: float = 0.0

    # Totals
    total_calls: int = 0
    total_input_tokens: int = 0
    total_output_tokens: int = 0
    total_cost_usd: float = 0.0
    total_errors: int = 0
    error_rate: float = 0.0

    # Tool loop stats
    total_tool_iterations: int = 0

    # Per-provider breakdown
    by_provider: list[ProviderStats] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["by_provider"] = [p.to_dict() if isinstance(p, ProviderStats) else p for p in self.by_provider]
        return d

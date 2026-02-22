"""End-of-run summary computation."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from time import monotonic

from ._types import LLMEvent, SpanData, RunSummary, ProviderStats


def compute_summary(
    events: list[LLMEvent],
    spans: list[SpanData],
    run_id: str,
    mode: str,
    pipeline_id: str,
    pipeline_version: str,
    started_at: str,
    started_at_mono: float,
) -> RunSummary:
    """Aggregate events into a RunSummary."""
    now = datetime.now(timezone.utc).isoformat()
    total_latency_ms = (monotonic() - started_at_mono) * 1000 if started_at_mono else 0.0

    total_input = 0
    total_output = 0
    total_cost = 0.0
    total_errors = 0
    total_tool_iterations = 0

    # Group by provider
    by_provider: dict[str, list[LLMEvent]] = defaultdict(list)
    for event in events:
        by_provider[event.provider].append(event)
        total_input += event.input_tokens
        total_output += event.output_tokens
        total_cost += event.estimated_cost_usd
        if not event.success:
            total_errors += 1
        if event.iteration > 0:
            total_tool_iterations = max(total_tool_iterations, event.iteration)

    provider_stats = []
    for provider, provider_events in sorted(by_provider.items()):
        latencies = [e.latency_ms for e in provider_events if e.latency_ms > 0]
        avg_latency = sum(latencies) / len(latencies) if latencies else 0.0
        p95_latency = _percentile(latencies, 95) if latencies else 0.0

        stats = ProviderStats(
            provider=provider,
            call_count=len(provider_events),
            total_input_tokens=sum(e.input_tokens for e in provider_events),
            total_output_tokens=sum(e.output_tokens for e in provider_events),
            total_cost_usd=sum(e.estimated_cost_usd for e in provider_events),
            avg_latency_ms=round(avg_latency, 2),
            p95_latency_ms=round(p95_latency, 2),
            error_count=sum(1 for e in provider_events if not e.success),
        )
        provider_stats.append(stats)

    total_calls = len(events)
    error_rate = (total_errors / total_calls) if total_calls > 0 else 0.0

    return RunSummary(
        run_id=run_id,
        pipeline_id=pipeline_id,
        pipeline_version=pipeline_version,
        mode=mode,
        started_at=started_at,
        ended_at=now,
        total_latency_ms=round(total_latency_ms, 2),
        total_calls=total_calls,
        total_input_tokens=total_input,
        total_output_tokens=total_output,
        total_cost_usd=round(total_cost, 6),
        total_errors=total_errors,
        error_rate=round(error_rate, 4),
        total_tool_iterations=total_tool_iterations,
        by_provider=provider_stats,
    )


def _percentile(values: list[float], pct: float) -> float:
    """Simple percentile calculation."""
    if not values:
        return 0.0
    sorted_vals = sorted(values)
    k = (len(sorted_vals) - 1) * (pct / 100.0)
    f = int(k)
    c = f + 1
    if c >= len(sorted_vals):
        return sorted_vals[-1]
    d = k - f
    return sorted_vals[f] + d * (sorted_vals[c] - sorted_vals[f])

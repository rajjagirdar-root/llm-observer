"""Tests for summary computation."""

import pytest
from time import monotonic
from llm_observer._aggregator import compute_summary
from llm_observer._types import LLMEvent, SpanData, OutputType, ErrorCategory


class TestComputeSummary:
    def test_empty_events(self):
        summary = compute_summary(
            events=[], spans=[], run_id="test",
            mode="daily", pipeline_id="pipe", pipeline_version="dev",
            started_at="2024-01-01T00:00:00Z", started_at_mono=monotonic(),
        )
        assert summary.total_calls == 0
        assert summary.total_cost_usd == 0.0
        assert summary.error_rate == 0.0
        assert summary.by_provider == []

    def test_mixed_events(self):
        events = [
            LLMEvent(
                provider="anthropic", model="claude-sonnet-4",
                input_tokens=1000, output_tokens=500,
                estimated_cost_usd=0.01, latency_ms=500.0,
            ),
            LLMEvent(
                provider="anthropic", model="claude-sonnet-4",
                input_tokens=2000, output_tokens=800,
                estimated_cost_usd=0.02, latency_ms=800.0,
            ),
            LLMEvent(
                provider="ollama", model="gemma3:1b",
                input_tokens=500, output_tokens=200,
                estimated_cost_usd=0.0, latency_ms=200.0,
            ),
            LLMEvent(
                provider="anthropic", model="claude-sonnet-4",
                success=False, error_category=ErrorCategory.TIMEOUT,
                latency_ms=30000.0,
            ),
        ]
        summary = compute_summary(
            events=events, spans=[], run_id="test",
            mode="daily", pipeline_id="pipe", pipeline_version="v1",
            started_at="2024-01-01T00:00:00Z", started_at_mono=monotonic() - 5,
        )
        assert summary.total_calls == 4
        assert summary.total_input_tokens == 3500
        assert summary.total_output_tokens == 1500
        assert summary.total_cost_usd == pytest.approx(0.03)
        assert summary.total_errors == 1
        assert summary.error_rate == pytest.approx(0.25)
        assert len(summary.by_provider) == 2

        # Check provider breakdown
        anthropic_stats = next(p for p in summary.by_provider if p.provider == "anthropic")
        assert anthropic_stats.call_count == 3
        assert anthropic_stats.error_count == 1

        ollama_stats = next(p for p in summary.by_provider if p.provider == "ollama")
        assert ollama_stats.call_count == 1
        assert ollama_stats.total_cost_usd == 0.0

    def test_tool_iterations_tracked(self):
        events = [
            LLMEvent(provider="anthropic", iteration=1),
            LLMEvent(provider="anthropic", iteration=2),
            LLMEvent(provider="anthropic", iteration=3),
        ]
        summary = compute_summary(
            events=events, spans=[], run_id="test",
            mode="daily", pipeline_id="pipe", pipeline_version="dev",
            started_at="2024-01-01T00:00:00Z", started_at_mono=monotonic(),
        )
        assert summary.total_tool_iterations == 3

    def test_summary_to_dict(self):
        events = [LLMEvent(provider="anthropic", latency_ms=100.0)]
        summary = compute_summary(
            events=events, spans=[], run_id="test",
            mode="daily", pipeline_id="pipe", pipeline_version="dev",
            started_at="2024-01-01T00:00:00Z", started_at_mono=monotonic(),
        )
        d = summary.to_dict()
        assert isinstance(d, dict)
        assert d["run_id"] == "test"
        assert isinstance(d["by_provider"], list)

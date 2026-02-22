"""Tests for LLMEvent, SpanData, RunSummary types."""

import pytest
from llm_observer._types import (
    LLMEvent, SpanData, RunSummary, ProviderStats,
    OutputType, ErrorCategory,
)


class TestLLMEvent:
    def test_defaults(self):
        event = LLMEvent()
        assert event.success is True
        assert event.output_type == OutputType.TEXT
        assert event.error_category == ErrorCategory.NONE
        assert event.input_tokens == 0
        assert event.metadata == {}

    def test_event_id_generated(self):
        e1 = LLMEvent()
        e2 = LLMEvent()
        assert e1.event_id != e2.event_id
        assert len(e1.event_id) == 16

    def test_to_dict(self):
        event = LLMEvent(
            provider="anthropic",
            model="claude-sonnet-4",
            operation="analyze",
            input_tokens=100,
            output_tokens=50,
            output_type=OutputType.JSON,
            error_category=ErrorCategory.NONE,
        )
        d = event.to_dict()
        assert d["provider"] == "anthropic"
        assert d["output_type"] == "json"
        assert d["error_category"] == "none"
        assert isinstance(d, dict)

    def test_to_dict_error_event(self):
        event = LLMEvent(
            success=False,
            output_type=OutputType.ERROR,
            error_category=ErrorCategory.RATE_LIMIT,
            error_message="429 Too Many Requests",
        )
        d = event.to_dict()
        assert d["success"] is False
        assert d["output_type"] == "error"
        assert d["error_category"] == "rate_limit"

    def test_metadata_isolation(self):
        e1 = LLMEvent()
        e2 = LLMEvent()
        e1.metadata["key"] = "value"
        assert "key" not in e2.metadata


class TestSpanData:
    def test_defaults(self):
        span = SpanData(name="test")
        assert span.name == "test"
        assert len(span.span_id) == 16

    def test_to_dict(self):
        span = SpanData(name="test", run_id="abc")
        d = span.to_dict()
        assert d["name"] == "test"
        assert d["run_id"] == "abc"


class TestRunSummary:
    def test_defaults(self):
        summary = RunSummary()
        assert summary.total_calls == 0
        assert summary.total_cost_usd == 0.0
        assert summary.by_provider == []

    def test_to_dict(self):
        summary = RunSummary(
            run_id="test123",
            pipeline_id="my-pipeline",
            total_calls=5,
            total_cost_usd=0.05,
            by_provider=[
                ProviderStats(provider="anthropic", call_count=3),
                ProviderStats(provider="ollama", call_count=2),
            ],
        )
        d = summary.to_dict()
        assert d["run_id"] == "test123"
        assert len(d["by_provider"]) == 2
        assert d["by_provider"][0]["provider"] == "anthropic"


class TestEnums:
    def test_output_type_values(self):
        assert OutputType.JSON.value == "json"
        assert OutputType.TEXT.value == "text"
        assert OutputType.TOOL_USE.value == "tool_use"
        assert OutputType.ERROR.value == "error"
        assert OutputType.EMPTY.value == "empty"

    def test_error_category_values(self):
        assert ErrorCategory.NONE.value == "none"
        assert ErrorCategory.RATE_LIMIT.value == "rate_limit"
        assert ErrorCategory.TIMEOUT.value == "timeout"
        assert ErrorCategory.CONNECTION.value == "connection"

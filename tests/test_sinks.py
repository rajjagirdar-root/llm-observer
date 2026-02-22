"""Tests for sink implementations."""

import json
import tempfile
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

from llm_observer._types import LLMEvent, RunSummary, ProviderStats
from llm_observer.sinks.jsonl import JsonlFileSink
from llm_observer.sinks.console import ConsoleSink
from llm_observer.sinks.supabase import SupabaseSink
from llm_observer.sinks.prometheus import PrometheusSink
from llm_observer.sinks.http import HttpSink


class TestJsonlFileSink:
    def test_writes_valid_jsonl(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            sink = JsonlFileSink(directory=tmpdir)
            event = LLMEvent(run_id="test123", provider="anthropic", model="claude-sonnet-4")
            sink.emit(event)

            summary = RunSummary(run_id="test123", total_calls=1)
            sink.on_run_complete(summary)

            path = Path(tmpdir) / "test123.jsonl"
            assert path.exists()

            lines = path.read_text().strip().split("\n")
            assert len(lines) == 2

            event_data = json.loads(lines[0])
            assert event_data["type"] == "event"
            assert event_data["provider"] == "anthropic"

            summary_data = json.loads(lines[1])
            assert summary_data["type"] == "summary"
            assert summary_data["total_calls"] == 1

    def test_creates_directory(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            nested = str(Path(tmpdir) / "a" / "b")
            sink = JsonlFileSink(directory=nested)
            assert Path(nested).exists()


class TestConsoleSink:
    def test_emit_verbose(self, caplog):
        sink = ConsoleSink(verbose=True)
        event = LLMEvent(
            provider="anthropic", model="claude-sonnet-4",
            operation="analyze", latency_ms=500,
            input_tokens=100, output_tokens=50,
        )
        with caplog.at_level("INFO"):
            sink.emit(event)

    def test_emit_quiet(self):
        sink = ConsoleSink(verbose=False)
        event = LLMEvent(provider="anthropic")
        # Should not crash
        sink.emit(event)

    def test_on_run_complete_no_crash(self):
        sink = ConsoleSink()
        summary = RunSummary(
            run_id="test", pipeline_id="pipe",
            total_calls=5, total_cost_usd=0.05, mode="daily",
            by_provider=[ProviderStats(provider="anthropic", call_count=5)],
        )
        # Should not crash even if rich is available
        sink.on_run_complete(summary)


class TestSupabaseSink:
    @patch("llm_observer.sinks.supabase.SupabaseSink._get_client")
    def test_emit_calls_insert(self, mock_get_client):
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client

        sink = SupabaseSink(url="https://x.supabase.co", key="test-key")
        event = LLMEvent(provider="anthropic")
        sink.emit(event)

        mock_client.table.assert_called_once_with("llm_telemetry")

    @patch("llm_observer.sinks.supabase.SupabaseSink._get_client")
    def test_error_swallowed(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.table.side_effect = RuntimeError("DB error")
        mock_get_client.return_value = mock_client

        sink = SupabaseSink(url="https://x.supabase.co", key="test-key")
        event = LLMEvent(provider="anthropic")
        # Should not raise
        sink.emit(event)

    def test_no_client_without_import(self):
        sink = SupabaseSink(url="https://x.supabase.co", key="test-key")
        # _get_client with invalid URL won't crash constructor
        assert sink._client is None


class TestPrometheusSink:
    def test_stub_no_crash(self):
        sink = PrometheusSink(port=9090)
        sink.emit(LLMEvent())
        sink.on_run_complete(RunSummary())


class TestHttpSink:
    def test_stub_buffers_events(self):
        sink = HttpSink(hub_url="https://hub.example.com")
        for _ in range(5):
            sink.emit(LLMEvent())
        assert len(sink._buffer) == 5

    def test_flush_on_limit(self):
        sink = HttpSink(hub_url="https://hub.example.com")
        sink._buffer_limit = 3
        for _ in range(3):
            sink.emit(LLMEvent())
        assert len(sink._buffer) == 0  # Flushed

    def test_on_run_complete_flushes(self):
        sink = HttpSink(hub_url="https://hub.example.com")
        sink.emit(LLMEvent())
        assert len(sink._buffer) == 1
        sink.on_run_complete(RunSummary())
        assert len(sink._buffer) == 0

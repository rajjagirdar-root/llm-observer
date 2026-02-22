"""Tests for Observer lifecycle, recording, and sink dispatch."""

import pytest
from llm_observer._observer import Observer, get_observer, get_current_run_id
from llm_observer._types import LLMEvent, RunSummary


class FakeSink:
    """Test sink that records calls."""

    def __init__(self):
        self.events: list[LLMEvent] = []
        self.summaries: list[RunSummary] = []

    def emit(self, event: LLMEvent) -> None:
        self.events.append(event)

    def on_run_complete(self, summary: RunSummary) -> None:
        self.summaries.append(summary)


class ErrorSink:
    """Sink that raises on every call."""

    def emit(self, event: LLMEvent) -> None:
        raise RuntimeError("Sink error")

    def on_run_complete(self, summary: RunSummary) -> None:
        raise RuntimeError("Sink error")


class TestObserverLifecycle:
    def test_start_and_finish_run(self):
        observer = Observer(pipeline_id="test")
        run_id = observer.start_run(mode="daily")
        assert len(run_id) == 16
        summary = observer.finish_run()
        assert summary.run_id == run_id
        assert summary.pipeline_id == "test"
        assert summary.mode == "daily"

    def test_get_observer_active(self):
        observer = Observer(pipeline_id="test")
        observer.start_run()
        assert get_observer() is observer
        observer.finish_run()
        assert get_observer() is None

    def test_get_current_run_id(self):
        observer = Observer(pipeline_id="test")
        run_id = observer.start_run()
        assert get_current_run_id() == run_id
        observer.finish_run()
        assert get_current_run_id() == ""


class TestObserverRecording:
    def test_record_stamps_identity(self):
        sink = FakeSink()
        observer = Observer(sinks=[sink], pipeline_id="my-pipeline")
        observer.start_run()

        event = LLMEvent(provider="anthropic", model="claude-sonnet-4")
        observer.record(event)

        assert event.run_id == observer._run_id
        assert event.pipeline_id == "my-pipeline"
        assert len(sink.events) == 1

        observer.finish_run()

    def test_record_dispatches_to_multiple_sinks(self):
        s1 = FakeSink()
        s2 = FakeSink()
        observer = Observer(sinks=[s1, s2], pipeline_id="test")
        observer.start_run()

        observer.record(LLMEvent())
        assert len(s1.events) == 1
        assert len(s2.events) == 1

        observer.finish_run()

    def test_record_without_run_is_noop(self):
        sink = FakeSink()
        observer = Observer(sinks=[sink], pipeline_id="test")
        observer.record(LLMEvent())
        assert len(sink.events) == 0

    def test_sink_error_does_not_propagate(self):
        error_sink = ErrorSink()
        fake_sink = FakeSink()
        observer = Observer(sinks=[error_sink, fake_sink], pipeline_id="test")
        observer.start_run()

        # Should not raise despite ErrorSink
        observer.record(LLMEvent())
        assert len(fake_sink.events) == 1

        # finish_run should also not raise
        summary = observer.finish_run()
        assert summary.total_calls == 1


class TestObserverSummary:
    def test_finish_run_sends_summary_to_sinks(self):
        sink = FakeSink()
        observer = Observer(sinks=[sink], pipeline_id="test")
        observer.start_run(mode="weekly")

        observer.record(LLMEvent(provider="anthropic", input_tokens=100, output_tokens=50))
        observer.record(LLMEvent(provider="ollama", input_tokens=200, output_tokens=100))

        summary = observer.finish_run()
        assert summary.total_calls == 2
        assert summary.total_input_tokens == 300
        assert summary.total_output_tokens == 150
        assert len(sink.summaries) == 1

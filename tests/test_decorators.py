"""Tests for @observe decorator and record_anthropic_call."""

import pytest
from unittest.mock import MagicMock

from llm_observer._observer import Observer
from llm_observer._decorators import observe, record_anthropic_call, _classify_output, _classify_error
from llm_observer._types import LLMEvent, OutputType, ErrorCategory


class FakeSink:
    def __init__(self):
        self.events = []
        self.summaries = []

    def emit(self, event):
        self.events.append(event)

    def on_run_complete(self, summary):
        self.summaries.append(summary)


class TestClassifyOutput:
    def test_dict_is_json(self):
        assert _classify_output({"a": 1}) == OutputType.JSON

    def test_list_is_json(self):
        assert _classify_output([1, 2]) == OutputType.JSON

    def test_string_is_text(self):
        assert _classify_output("hello") == OutputType.TEXT

    def test_none_is_empty(self):
        assert _classify_output(None) == OutputType.EMPTY

    def test_empty_string_is_empty(self):
        assert _classify_output("   ") == OutputType.EMPTY

    def test_parse_error_is_error(self):
        assert _classify_output({"parse_error": True}) == OutputType.ERROR


class TestClassifyError:
    def test_rate_limit(self):
        assert _classify_error(Exception("429 Too Many Requests")) == ErrorCategory.RATE_LIMIT

    def test_timeout(self):
        assert _classify_error(TimeoutError("timed out")) == ErrorCategory.TIMEOUT

    def test_connection(self):
        assert _classify_error(ConnectionError("refused")) == ErrorCategory.CONNECTION

    def test_unknown(self):
        assert _classify_error(Exception("something weird")) == ErrorCategory.UNKNOWN


class TestObserveDecorator:
    @pytest.mark.asyncio
    async def test_records_successful_call(self):
        sink = FakeSink()
        observer = Observer(sinks=[sink], pipeline_id="test")
        observer.start_run()

        @observe(provider="ollama", operation="test_op")
        async def my_func(text, model="gemma3:1b"):
            return {"result": "ok"}

        result = await my_func("hello")
        assert result == {"result": "ok"}
        assert len(sink.events) == 1
        event = sink.events[0]
        assert event.provider == "ollama"
        assert event.operation == "test_op"
        assert event.success is True
        assert event.output_type == OutputType.JSON
        assert event.output_hash  # Should have been computed
        assert event.structure_hash

        observer.finish_run()

    @pytest.mark.asyncio
    async def test_records_error(self):
        sink = FakeSink()
        observer = Observer(sinks=[sink], pipeline_id="test")
        observer.start_run()

        @observe(provider="anthropic", operation="failing")
        async def failing_func():
            raise TimeoutError("request timed out")

        with pytest.raises(TimeoutError):
            await failing_func()

        assert len(sink.events) == 1
        event = sink.events[0]
        assert event.success is False
        assert event.error_category == ErrorCategory.TIMEOUT

        observer.finish_run()

    @pytest.mark.asyncio
    async def test_noop_without_observer(self):
        @observe(provider="ollama", operation="test")
        async def my_func():
            return "ok"

        result = await my_func()
        assert result == "ok"

    @pytest.mark.asyncio
    async def test_extracts_model_from_kwargs(self):
        sink = FakeSink()
        observer = Observer(sinks=[sink], pipeline_id="test")
        observer.start_run()

        @observe(provider="ollama")
        async def my_func(text, model="default"):
            return "ok"

        await my_func("hi", model="custom-model")
        assert sink.events[0].model == "custom-model"

        observer.finish_run()


class TestRecordAnthropicCall:
    def test_records_event(self):
        sink = FakeSink()
        observer = Observer(sinks=[sink], pipeline_id="test")
        observer.start_run()

        mock_response = MagicMock()
        mock_response.usage = MagicMock(input_tokens=500, output_tokens=200)
        mock_response.content = [MagicMock(type="text")]

        record_anthropic_call(
            mock_response,
            model="claude-sonnet-4",
            iteration=1,
            latency_ms=1234.5,
        )

        assert len(sink.events) == 1
        event = sink.events[0]
        assert event.provider == "anthropic"
        assert event.model == "claude-sonnet-4"
        assert event.input_tokens == 500
        assert event.output_tokens == 200
        assert event.iteration == 1
        assert event.output_type == OutputType.TEXT

        observer.finish_run()

    def test_detects_tool_use(self):
        sink = FakeSink()
        observer = Observer(sinks=[sink], pipeline_id="test")
        observer.start_run()

        mock_response = MagicMock()
        mock_response.usage = MagicMock(input_tokens=100, output_tokens=50)
        mock_response.content = [MagicMock(type="tool_use")]

        record_anthropic_call(mock_response, model="claude-sonnet-4")
        assert sink.events[0].output_type == OutputType.TOOL_USE

        observer.finish_run()

    def test_noop_without_observer(self):
        mock_response = MagicMock()
        # Should not raise
        record_anthropic_call(mock_response, model="test")

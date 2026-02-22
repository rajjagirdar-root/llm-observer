"""Tests for span context manager."""

import asyncio
import pytest
from llm_observer._observer import Observer, get_current_span
from llm_observer._span import span


class FakeSink:
    def __init__(self):
        self.events = []
        self.summaries = []

    def emit(self, event):
        self.events.append(event)

    def on_run_complete(self, summary):
        self.summaries.append(summary)


class TestSpan:
    @pytest.mark.asyncio
    async def test_basic_span(self):
        observer = Observer(pipeline_id="test")
        observer.start_run()

        async with span("my-span") as s:
            assert s.name == "my-span"
            assert s.run_id == observer._run_id

        assert len(observer._spans) == 1
        recorded = observer._spans[0]
        assert recorded.name == "my-span"
        assert recorded.latency_ms > 0
        assert recorded.started_at
        assert recorded.ended_at

        observer.finish_run()

    @pytest.mark.asyncio
    async def test_nested_spans(self):
        observer = Observer(pipeline_id="test")
        observer.start_run()

        async with span("outer") as outer_span:
            async with span("inner") as inner_span:
                assert inner_span.parent_span_id == outer_span.span_id

        assert len(observer._spans) == 2
        observer.finish_run()

    @pytest.mark.asyncio
    async def test_span_restores_parent(self):
        observer = Observer(pipeline_id="test")
        observer.start_run()

        async with span("outer") as outer_span:
            async with span("inner"):
                pass
            # After inner exits, current span should be outer again
            assert get_current_span() is outer_span

        # After outer exits, no current span
        assert get_current_span() is None
        observer.finish_run()

    @pytest.mark.asyncio
    async def test_noop_without_observer(self):
        async with span("noop") as s:
            assert s.name == "noop"
        # Should not raise

    @pytest.mark.asyncio
    async def test_metadata(self):
        observer = Observer(pipeline_id="test")
        observer.start_run()

        async with span("meta", key="value") as s:
            assert s.metadata == {"key": "value"}

        observer.finish_run()

    @pytest.mark.asyncio
    async def test_concurrent_spans_isolation(self):
        observer = Observer(pipeline_id="test")
        observer.start_run()

        results = []

        async def task(name):
            async with span(name) as s:
                await asyncio.sleep(0.01)
                results.append(s.name)

        await asyncio.gather(task("a"), task("b"))
        assert set(results) == {"a", "b"}
        assert len(observer._spans) == 2

        observer.finish_run()

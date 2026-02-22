"""Prometheus sink — stub with metric definitions for Grafana."""

from __future__ import annotations

import logging

from .._types import LLMEvent, RunSummary

logger = logging.getLogger(__name__)

# Metric definitions (for when prometheus_client is available):
#
# llm_call_duration_seconds = Histogram(
#     "llm_call_duration_seconds",
#     "Duration of LLM API calls",
#     ["provider", "model", "operation", "pipeline_id"],
#     buckets=[0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0],
# )
#
# llm_calls_total = Counter(
#     "llm_calls_total",
#     "Total LLM API calls",
#     ["provider", "model", "operation", "pipeline_id", "success"],
# )
#
# llm_tokens_total = Counter(
#     "llm_tokens_total",
#     "Total tokens consumed",
#     ["provider", "model", "pipeline_id", "direction"],  # direction: input/output
# )
#
# llm_cost_usd_total = Counter(
#     "llm_cost_usd_total",
#     "Total estimated cost in USD",
#     ["provider", "model", "pipeline_id"],
# )
#
# llm_fallback_total = Counter(
#     "llm_fallback_total",
#     "Total LLM fallback events",
#     ["provider", "operation", "pipeline_id", "error_category"],
# )
#
# Grafana dashboard queries:
#   Rate of calls: rate(llm_calls_total[5m])
#   Cost per hour: rate(llm_cost_usd_total[1h]) * 3600
#   P95 latency:  histogram_quantile(0.95, rate(llm_call_duration_seconds_bucket[5m]))
#   Error rate:   rate(llm_calls_total{success="false"}[5m]) / rate(llm_calls_total[5m])


class PrometheusSink:
    """Stub sink for Prometheus metrics. Enable with prometheus_client installed."""

    def __init__(self, port: int = 9090):
        self._port = port
        logger.info("PrometheusSink: stub initialized (port=%d). Install prometheus_client to enable.", port)

    def emit(self, event: LLMEvent) -> None:
        pass  # Stub — would update counters/histograms here

    def on_run_complete(self, summary: RunSummary) -> None:
        pass  # Stub — would update run-level gauges here

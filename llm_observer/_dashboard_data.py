"""Data loading layer for the LLM Observer dashboard."""

from __future__ import annotations

import json
import logging
import os
from abc import ABC, abstractmethod
from collections import defaultdict
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

def list_run_files(directory: str | Path) -> list[Path]:
    """Return .jsonl files sorted newest-first by modification time."""
    d = Path(directory)
    if not d.is_dir():
        return []
    files = sorted(d.glob("*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)
    return files


def _parse_jsonl(path: Path) -> list[dict[str, Any]]:
    """Read all JSON lines from a file."""
    lines: list[dict[str, Any]] = []
    with open(path, "r") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    lines.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    return lines


def _synthesize_summary(events: list[dict[str, Any]], run_id: str) -> dict[str, Any]:
    """Build a summary dict from events when no summary line exists."""
    total_input = 0
    total_output = 0
    total_cost = 0.0
    total_errors = 0
    max_iteration = 0
    started_at = ""
    ended_at = ""
    pipeline_id = ""
    pipeline_version = ""
    mode = ""
    by_provider: dict[str, list[dict[str, Any]]] = defaultdict(list)

    for ev in events:
        total_input += ev.get("input_tokens", 0)
        total_output += ev.get("output_tokens", 0)
        total_cost += ev.get("estimated_cost_usd", 0.0)
        if not ev.get("success", True):
            total_errors += 1
        max_iteration = max(max_iteration, ev.get("iteration", 0))
        by_provider[ev.get("provider", "unknown")].append(ev)
        if not started_at or ev.get("started_at", "") < started_at:
            started_at = ev.get("started_at", "")
        if not ended_at or ev.get("ended_at", "") > ended_at:
            ended_at = ev.get("ended_at", "")
        if not pipeline_id:
            pipeline_id = ev.get("pipeline_id", "")
        if not pipeline_version:
            pipeline_version = ev.get("pipeline_version", "")
        if not mode:
            mode = ev.get("mode", "")

    total_calls = len(events)
    error_rate = (total_errors / total_calls) if total_calls > 0 else 0.0

    provider_stats = []
    for provider, pevents in sorted(by_provider.items()):
        latencies = [e.get("latency_ms", 0) for e in pevents if e.get("latency_ms", 0) > 0]
        avg_lat = sum(latencies) / len(latencies) if latencies else 0.0
        provider_stats.append({
            "provider": provider,
            "call_count": len(pevents),
            "total_input_tokens": sum(e.get("input_tokens", 0) for e in pevents),
            "total_output_tokens": sum(e.get("output_tokens", 0) for e in pevents),
            "total_cost_usd": sum(e.get("estimated_cost_usd", 0.0) for e in pevents),
            "avg_latency_ms": round(avg_lat, 2),
            "error_count": sum(1 for e in pevents if not e.get("success", True)),
        })

    return {
        "type": "summary",
        "run_id": run_id,
        "pipeline_id": pipeline_id,
        "pipeline_version": pipeline_version,
        "mode": mode,
        "started_at": started_at,
        "ended_at": ended_at,
        "total_latency_ms": 0.0,
        "total_calls": total_calls,
        "total_input_tokens": total_input,
        "total_output_tokens": total_output,
        "total_cost_usd": round(total_cost, 6),
        "total_errors": total_errors,
        "error_rate": round(error_rate, 4),
        "total_tool_iterations": max_iteration,
        "by_provider": provider_stats,
    }


def _aggregate_summaries(runs: list[dict[str, Any]]) -> dict[str, Any]:
    """Build cross-run aggregates from a list of summary dicts."""
    total_runs = len(runs)
    total_cost = sum(r.get("total_cost_usd", 0.0) for r in runs)
    total_tokens = sum(r.get("total_input_tokens", 0) + r.get("total_output_tokens", 0) for r in runs)
    total_calls = sum(r.get("total_calls", 0) for r in runs)
    total_errors = sum(r.get("total_errors", 0) for r in runs)
    error_rate = (total_errors / total_calls) if total_calls > 0 else 0.0

    provider_totals: dict[str, dict[str, Any]] = defaultdict(
        lambda: {"calls": 0, "cost": 0.0, "tokens": 0, "errors": 0}
    )
    for r in runs:
        for p in r.get("by_provider", []):
            name = p.get("provider", "unknown")
            provider_totals[name]["calls"] += p.get("call_count", 0)
            provider_totals[name]["cost"] += p.get("total_cost_usd", 0.0)
            provider_totals[name]["tokens"] += p.get("total_input_tokens", 0) + p.get("total_output_tokens", 0)
            provider_totals[name]["errors"] += p.get("error_count", 0)

    cost_timeline = []
    for r in reversed(runs):  # oldest first
        cost_timeline.append({
            "run_id": r.get("run_id", ""),
            "started_at": r.get("started_at", ""),
            "mode": r.get("mode", ""),
            "pipeline_id": r.get("pipeline_id", ""),
            "cost": r.get("total_cost_usd", 0.0),
        })

    return {
        "total_runs": total_runs,
        "total_cost": round(total_cost, 6),
        "total_tokens": total_tokens,
        "total_calls": total_calls,
        "total_errors": total_errors,
        "error_rate": round(error_rate, 4),
        "by_provider": {k: v for k, v in sorted(provider_totals.items())},
        "cost_timeline": cost_timeline,
        "runs": runs,
    }


# ---------------------------------------------------------------------------
# DataSource ABC
# ---------------------------------------------------------------------------

class DataSource(ABC):
    """Interface for loading telemetry data."""

    @abstractmethod
    def load_all_runs(self) -> list[dict[str, Any]]:
        """Return summary dicts for all runs, newest first."""

    @abstractmethod
    def load_run(self, run_id: str) -> dict[str, Any] | None:
        """Load a single run: {summary: {...}, events: [...]}."""

    def aggregate_across_runs(self) -> dict[str, Any]:
        """Cross-run aggregates for the overview page."""
        return _aggregate_summaries(self.load_all_runs())


# ---------------------------------------------------------------------------
# LocalDataSource — reads from JSONL files on disk
# ---------------------------------------------------------------------------

class LocalDataSource(DataSource):
    """Reads telemetry from local JSONL files."""

    def __init__(self, directory: str | Path = "data/telemetry"):
        self.directory = Path(directory)

    def load_all_runs(self) -> list[dict[str, Any]]:
        results = []
        for path in list_run_files(self.directory):
            run_id = path.stem
            lines = _parse_jsonl(path)
            summaries = [l for l in lines if l.get("type") == "summary"]
            events = [l for l in lines if l.get("type") == "event"]
            summary = summaries[0] if summaries else _synthesize_summary(events, run_id)
            results.append(summary)
        return results

    def load_run(self, run_id: str) -> dict[str, Any] | None:
        path = self.directory / f"{run_id}.jsonl"
        if not path.exists():
            return None
        lines = _parse_jsonl(path)
        events = [l for l in lines if l.get("type") == "event"]
        summaries = [l for l in lines if l.get("type") == "summary"]
        summary = summaries[0] if summaries else _synthesize_summary(events, run_id)
        return {"summary": summary, "events": events}


# ---------------------------------------------------------------------------
# SupabaseDataSource — reads from Supabase tables
# ---------------------------------------------------------------------------

class SupabaseDataSource(DataSource):
    """Reads telemetry from Supabase tables."""

    def __init__(
        self,
        url: str,
        key: str,
        events_table: str = "llm_telemetry",
        summaries_table: str = "llm_run_summaries",
    ):
        self._url = url
        self._key = key
        self._events_table = events_table
        self._summaries_table = summaries_table
        self._client: Any = None

    def _get_client(self) -> Any:
        """Lazy-init Supabase client."""
        if self._client is None:
            from supabase import create_client
            self._client = create_client(self._url, self._key)
        return self._client

    def load_all_runs(self) -> list[dict[str, Any]]:
        client = self._get_client()
        resp = (
            client.table(self._summaries_table)
            .select("*")
            .order("started_at", desc=True)
            .execute()
        )
        runs = resp.data or []
        # Normalize: ensure by_provider is a list (stored as JSONB)
        for r in runs:
            bp = r.get("by_provider")
            if isinstance(bp, str):
                try:
                    r["by_provider"] = json.loads(bp)
                except (json.JSONDecodeError, TypeError):
                    r["by_provider"] = []
            r.setdefault("type", "summary")
        return runs

    def load_run(self, run_id: str) -> dict[str, Any] | None:
        client = self._get_client()

        # Fetch summary
        summary_resp = (
            client.table(self._summaries_table)
            .select("*")
            .eq("run_id", run_id)
            .limit(1)
            .execute()
        )
        summaries = summary_resp.data or []

        # Fetch events
        events_resp = (
            client.table(self._events_table)
            .select("*")
            .eq("run_id", run_id)
            .order("started_at", desc=False)
            .execute()
        )
        events = events_resp.data or []

        if not summaries and not events:
            return None

        if summaries:
            summary = summaries[0]
            bp = summary.get("by_provider")
            if isinstance(bp, str):
                try:
                    summary["by_provider"] = json.loads(bp)
                except (json.JSONDecodeError, TypeError):
                    summary["by_provider"] = []
            summary.setdefault("type", "summary")
        else:
            summary = _synthesize_summary(events, run_id)

        return {"summary": summary, "events": events}


# ---------------------------------------------------------------------------
# Factory
# ---------------------------------------------------------------------------

def get_data_source(source: str = "auto", **kwargs: Any) -> DataSource:
    """
    Build the appropriate DataSource.

    source="local"    -> LocalDataSource(directory=kwargs["directory"])
    source="supabase" -> SupabaseDataSource(url=..., key=...)
    source="auto"     -> Supabase if env vars set, else local
    """
    if source == "local":
        return LocalDataSource(directory=kwargs.get("directory", "data/telemetry"))

    if source == "supabase":
        url = kwargs.get("url") or os.getenv("LLM_OBSERVER_SUPABASE_URL", "")
        key = kwargs.get("key") or os.getenv("LLM_OBSERVER_SUPABASE_KEY", "")
        if not url or not key:
            raise ValueError("Supabase source requires url and key (pass them or set LLM_OBSERVER_SUPABASE_URL / LLM_OBSERVER_SUPABASE_KEY)")
        return SupabaseDataSource(url=url, key=key)

    # auto: prefer Supabase if env vars are present
    url = kwargs.get("url") or os.getenv("LLM_OBSERVER_SUPABASE_URL", "")
    key = kwargs.get("key") or os.getenv("LLM_OBSERVER_SUPABASE_KEY", "")
    if url and key:
        logger.info("Auto-detected Supabase config, using SupabaseDataSource")
        return SupabaseDataSource(url=url, key=key)

    return LocalDataSource(directory=kwargs.get("directory", "data/telemetry"))


# ---------------------------------------------------------------------------
# Backward-compatible module-level functions
# ---------------------------------------------------------------------------

def load_run(directory: str | Path, run_id: str) -> dict[str, Any] | None:
    """Load a single run: {summary: {...}, events: [...]}."""
    return LocalDataSource(directory).load_run(run_id)


def load_all_runs(directory: str | Path) -> list[dict[str, Any]]:
    """Load summary dicts for all runs, newest first."""
    return LocalDataSource(directory).load_all_runs()


def aggregate_across_runs(directory: str | Path) -> dict[str, Any]:
    """Cross-run aggregates for the overview page."""
    return LocalDataSource(directory).aggregate_across_runs()

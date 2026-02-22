"""Observer configuration."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ObserverConfig:
    """Configuration for the LLM Observer."""

    # Pipeline identity
    pipeline_id: str | None = None

    # JSONL sink
    jsonl_dir: str = "data/telemetry"

    # Console sink
    console: bool = True
    console_verbose: bool = False

    # Supabase sink (independent connection)
    supabase_url: str = ""
    supabase_key: str = ""
    supabase_events_table: str = "llm_telemetry"
    supabase_summaries_table: str = "llm_run_summaries"

    # Content capture (input/output tracing)
    capture_content: bool = True
    content_max_length: int = 2000

    # Hub server (future)
    hub_url: str = ""

    # Prometheus (future)
    prometheus_port: int = 0

    @classmethod
    def from_env(cls) -> ObserverConfig:
        """Build config from LLM_OBSERVER_* environment variables."""
        return cls(
            pipeline_id=os.getenv("LLM_OBSERVER_PIPELINE_ID") or None,
            jsonl_dir=os.getenv("LLM_OBSERVER_JSONL_DIR", "data/telemetry"),
            console=os.getenv("LLM_OBSERVER_CONSOLE", "true").lower() in ("true", "1", "yes"),
            console_verbose=os.getenv("LLM_OBSERVER_CONSOLE_VERBOSE", "false").lower() in ("true", "1", "yes"),
            supabase_url=os.getenv("LLM_OBSERVER_SUPABASE_URL", ""),
            supabase_key=os.getenv("LLM_OBSERVER_SUPABASE_KEY", ""),
            supabase_events_table=os.getenv("LLM_OBSERVER_SUPABASE_EVENTS_TABLE", "llm_telemetry"),
            supabase_summaries_table=os.getenv("LLM_OBSERVER_SUPABASE_SUMMARIES_TABLE", "llm_run_summaries"),
            capture_content=os.getenv("LLM_OBSERVER_CAPTURE_CONTENT", "true").lower() in ("true", "1", "yes"),
            content_max_length=int(os.getenv("LLM_OBSERVER_CONTENT_MAX_LENGTH", "2000")),
            hub_url=os.getenv("LLM_OBSERVER_HUB_URL", ""),
            prometheus_port=int(os.getenv("LLM_OBSERVER_PROMETHEUS_PORT", "0")),
        )

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ObserverConfig:
        """Build config from a dictionary."""
        known_fields = {f.name for f in cls.__dataclass_fields__.values()}
        filtered = {k: v for k, v in data.items() if k in known_fields}
        return cls(**filtered)

"""Supabase sink — independent connection for telemetry storage."""

from __future__ import annotations

import logging
from typing import Any

from .._types import LLMEvent, RunSummary

logger = logging.getLogger(__name__)


class SupabaseSink:
    """
    Writes telemetry to a dedicated Supabase project.

    Takes its own URL + key — completely separate from the host app's Supabase.
    Never raises exceptions; all errors are logged and swallowed.
    """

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
            try:
                from supabase import create_client
                self._client = create_client(self._url, self._key)
            except Exception as exc:
                logger.warning("SupabaseSink: failed to create client: %s", exc)
                return None
        return self._client

    def emit(self, event: LLMEvent) -> None:
        try:
            client = self._get_client()
            if client is None:
                return
            data = event.to_dict()
            client.table(self._events_table).insert(data).execute()
        except Exception as exc:
            logger.warning("SupabaseSink.emit() failed: %s", exc)

    def on_run_complete(self, summary: RunSummary) -> None:
        try:
            client = self._get_client()
            if client is None:
                return
            data = summary.to_dict()
            client.table(self._summaries_table).upsert(
                data, on_conflict="run_id"
            ).execute()
        except Exception as exc:
            logger.warning("SupabaseSink.on_run_complete() failed: %s", exc)

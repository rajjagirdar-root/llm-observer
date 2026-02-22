"""HTTP sink — stub for future hub server."""

from __future__ import annotations

import logging

from .._types import LLMEvent, RunSummary

logger = logging.getLogger(__name__)

# Hub API contract:
#
# POST /v1/events
#   Request:  { "events": [LLMEvent.to_dict(), ...] }
#   Response: { "accepted": int, "errors": [] }
#
# POST /v1/runs
#   Request:  RunSummary.to_dict()
#   Response: { "run_id": str, "status": "ok" }
#
# Headers:
#   Authorization: Bearer <hub_api_key>
#   Content-Type: application/json
#   X-Pipeline-ID: <pipeline_id>


class HttpSink:
    """Stub sink for the future centralized hub server."""

    def __init__(self, hub_url: str = "", api_key: str = ""):
        self._hub_url = hub_url.rstrip("/")
        self._api_key = api_key
        self._buffer: list[dict] = []
        self._buffer_limit = 50
        logger.info("HttpSink: stub initialized (url=%s). Hub server not yet available.", hub_url)

    def emit(self, event: LLMEvent) -> None:
        # Buffer events for batch POST
        self._buffer.append(event.to_dict())
        if len(self._buffer) >= self._buffer_limit:
            self._flush_events()

    def on_run_complete(self, summary: RunSummary) -> None:
        self._flush_events()
        # Would POST /v1/runs with summary.to_dict()
        pass

    def _flush_events(self) -> None:
        if not self._buffer:
            return
        # Would POST /v1/events with {"events": self._buffer}
        self._buffer.clear()

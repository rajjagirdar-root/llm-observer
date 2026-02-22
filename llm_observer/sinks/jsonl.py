"""JSONL file sink — one file per run."""

from __future__ import annotations

import json
import logging
from pathlib import Path

from .._types import LLMEvent, RunSummary

logger = logging.getLogger(__name__)


class JsonlFileSink:
    """Writes events to a JSONL file, one file per run."""

    def __init__(self, directory: str = "data/telemetry"):
        self._directory = Path(directory)
        self._directory.mkdir(parents=True, exist_ok=True)
        self._file = None
        self._run_id = ""

    def _ensure_file(self, run_id: str):
        if self._run_id != run_id or self._file is None:
            if self._file is not None:
                self._file.close()
            self._run_id = run_id
            path = self._directory / f"{run_id}.jsonl"
            self._file = open(path, "a")

    def emit(self, event: LLMEvent) -> None:
        try:
            self._ensure_file(event.run_id)
            line = json.dumps({"type": "event", **event.to_dict()}, default=str)
            self._file.write(line + "\n")
            self._file.flush()
        except Exception as exc:
            logger.warning("JsonlFileSink.emit() failed: %s", exc)

    def on_run_complete(self, summary: RunSummary) -> None:
        try:
            self._ensure_file(summary.run_id)
            line = json.dumps({"type": "summary", **summary.to_dict()}, default=str)
            self._file.write(line + "\n")
            self._file.flush()
            self._file.close()
            self._file = None
        except Exception as exc:
            logger.warning("JsonlFileSink.on_run_complete() failed: %s", exc)

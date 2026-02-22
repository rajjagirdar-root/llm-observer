"""Tests for ObserverConfig."""

import os
import pytest
from unittest.mock import patch

from llm_observer.config import ObserverConfig
from llm_observer._observer import Observer


class TestObserverConfig:
    def test_defaults(self):
        cfg = ObserverConfig()
        assert cfg.pipeline_id is None
        assert cfg.jsonl_dir == "data/telemetry"
        assert cfg.console is True
        assert cfg.console_verbose is False
        assert cfg.supabase_url == ""

    def test_from_dict(self):
        cfg = ObserverConfig.from_dict({
            "pipeline_id": "my-service",
            "jsonl_dir": "/tmp/telemetry",
            "console": False,
            "unknown_key": "ignored",
        })
        assert cfg.pipeline_id == "my-service"
        assert cfg.jsonl_dir == "/tmp/telemetry"
        assert cfg.console is False

    @patch.dict(os.environ, {
        "LLM_OBSERVER_PIPELINE_ID": "env-pipeline",
        "LLM_OBSERVER_JSONL_DIR": "/var/log/telemetry",
        "LLM_OBSERVER_CONSOLE": "false",
        "LLM_OBSERVER_CONSOLE_VERBOSE": "true",
        "LLM_OBSERVER_SUPABASE_URL": "https://obs.supabase.co",
        "LLM_OBSERVER_SUPABASE_KEY": "secret",
    })
    def test_from_env(self):
        cfg = ObserverConfig.from_env()
        assert cfg.pipeline_id == "env-pipeline"
        assert cfg.jsonl_dir == "/var/log/telemetry"
        assert cfg.console is False
        assert cfg.console_verbose is True
        assert cfg.supabase_url == "https://obs.supabase.co"
        assert cfg.supabase_key == "secret"


class TestFromConfig:
    def test_builds_observer_with_sinks(self):
        cfg = ObserverConfig(
            pipeline_id="test",
            jsonl_dir="",  # Disable JSONL
            console=False,
        )
        observer = Observer.from_config(cfg)
        assert observer.pipeline_id == "test"
        assert len(observer.sinks) == 0  # Both disabled

    def test_builds_with_jsonl_and_console(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmpdir:
            cfg = ObserverConfig(
                pipeline_id="test",
                jsonl_dir=tmpdir,
                console=True,
            )
            observer = Observer.from_config(cfg)
            assert len(observer.sinks) == 2  # JSONL + Console

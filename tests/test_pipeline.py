"""Tests for pipeline identity resolution."""

import pytest
from unittest.mock import patch, MagicMock
from llm_observer._pipeline import resolve_pipeline_id, resolve_pipeline_version


class TestResolvePipelineId:
    def test_configured_name_takes_precedence(self):
        assert resolve_pipeline_id("my-service") == "my-service"

    def test_empty_string_falls_through(self):
        result = resolve_pipeline_id("")
        assert result  # Should auto-detect something

    def test_none_falls_through(self):
        result = resolve_pipeline_id(None)
        assert result  # Should auto-detect something

    @patch("llm_observer._pipeline.subprocess.run")
    def test_git_remote_extraction(self, mock_run):
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout="git@github.com:org/my-repo.git\n",
        )
        result = resolve_pipeline_id(None)
        assert result == "my-repo"

    @patch("llm_observer._pipeline.subprocess.run")
    def test_https_remote_extraction(self, mock_run):
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout="https://github.com/org/my-repo.git\n",
        )
        result = resolve_pipeline_id(None)
        assert result == "my-repo"

    @patch("llm_observer._pipeline.subprocess.run", side_effect=FileNotFoundError)
    def test_no_git_falls_to_directory(self, mock_run):
        result = resolve_pipeline_id(None)
        assert result  # Falls back to cwd name


class TestResolvePipelineVersion:
    @patch("llm_observer._pipeline.subprocess.run")
    def test_returns_commit_hash(self, mock_run):
        # First call (describe) fails, second (rev-parse) succeeds
        mock_run.side_effect = [
            MagicMock(returncode=1, stdout=""),
            MagicMock(returncode=0, stdout="abc1234\n"),
        ]
        assert resolve_pipeline_version() == "abc1234"

    @patch("llm_observer._pipeline.subprocess.run")
    def test_returns_tag(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0, stdout="v1.2.3\n")
        assert resolve_pipeline_version() == "v1.2.3"

    @patch("llm_observer._pipeline.subprocess.run", side_effect=FileNotFoundError)
    def test_no_git_returns_dev(self, mock_run):
        assert resolve_pipeline_version() == "dev"

"""Pipeline identity auto-detection."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path


def resolve_pipeline_id(configured_name: str | None = None) -> str:
    """Return configured name if set, else auto-detect from git or directory."""
    if configured_name:
        return configured_name

    # Try git remote
    try:
        result = subprocess.run(
            ["git", "remote", "get-url", "origin"],
            capture_output=True, text=True, timeout=5,
        )
        if result.returncode == 0 and result.stdout.strip():
            url = result.stdout.strip()
            # Extract repo name from URL
            name = url.rstrip("/").rsplit("/", 1)[-1]
            if name.endswith(".git"):
                name = name[:-4]
            if name:
                return name
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    # Fall back to current directory name
    cwd = Path.cwd().name
    return cwd if cwd else "unknown"


def resolve_pipeline_version() -> str:
    """Return git tag or short commit hash, or 'dev'."""
    # Try git describe (tag)
    try:
        result = subprocess.run(
            ["git", "describe", "--tags", "--exact-match"],
            capture_output=True, text=True, timeout=5,
        )
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout.strip()
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    # Try short commit hash
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            capture_output=True, text=True, timeout=5,
        )
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout.strip()
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    return "dev"

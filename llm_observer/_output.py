"""JSON output fingerprinting for drift detection."""

from __future__ import annotations

import hashlib
import json
from typing import Any


def compute_output_hash(output: Any) -> str:
    """SHA-256[:16] of deterministically serialized output."""
    serialized = json.dumps(output, sort_keys=True, default=str)
    return hashlib.sha256(serialized.encode()).hexdigest()[:16]


def _extract_structure(obj: Any) -> Any:
    """Recursively extract keys and types, ignoring values."""
    if isinstance(obj, dict):
        return {k: _extract_structure(v) for k, v in sorted(obj.items())}
    elif isinstance(obj, list):
        if obj:
            return [_extract_structure(obj[0])]
        return []
    else:
        return type(obj).__name__


def compute_structure_hash(output: Any) -> str:
    """Hash of the structural skeleton (keys + types, not values)."""
    structure = _extract_structure(output)
    serialized = json.dumps(structure, sort_keys=True, default=str)
    return hashlib.sha256(serialized.encode()).hexdigest()[:16]


def _compute_depth(obj: Any, current: int = 0) -> int:
    if isinstance(obj, dict):
        if not obj:
            return current
        return max(_compute_depth(v, current + 1) for v in obj.values())
    elif isinstance(obj, list):
        if not obj:
            return current
        return max(_compute_depth(v, current + 1) for v in obj)
    return current


def _count_elements(obj: Any) -> int:
    if isinstance(obj, dict):
        return sum(1 + _count_elements(v) for v in obj.values())
    elif isinstance(obj, list):
        return sum(_count_elements(v) for v in obj)
    return 0


def compute_json_stats(output: Any) -> dict[str, Any]:
    """Lightweight structural metadata for JSON outputs."""
    stats: dict[str, Any] = {}

    if isinstance(output, dict):
        stats["key_count"] = len(output)
        stats["max_depth"] = _compute_depth(output)
        stats["total_elements"] = _count_elements(output)
    elif isinstance(output, list):
        stats["key_count"] = 0
        stats["max_depth"] = _compute_depth(output)
        stats["total_elements"] = len(output)
        stats["array_lengths"] = [len(output)]
    else:
        stats["key_count"] = 0
        stats["max_depth"] = 0
        stats["total_elements"] = 1

    # Collect array lengths from nested structures
    if isinstance(output, dict):
        array_lengths = []
        _collect_array_lengths(output, array_lengths)
        if array_lengths:
            stats["array_lengths"] = array_lengths

    return stats


def _collect_array_lengths(obj: Any, lengths: list[int]) -> None:
    if isinstance(obj, dict):
        for v in obj.values():
            _collect_array_lengths(v, lengths)
    elif isinstance(obj, list):
        lengths.append(len(obj))
        for v in obj:
            _collect_array_lengths(v, lengths)

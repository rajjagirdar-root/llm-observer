"""Tests for output fingerprinting."""

import pytest
from llm_observer._output import (
    compute_output_hash,
    compute_structure_hash,
    compute_json_stats,
)


class TestOutputHash:
    def test_deterministic(self):
        data = {"a": 1, "b": [2, 3]}
        h1 = compute_output_hash(data)
        h2 = compute_output_hash(data)
        assert h1 == h2

    def test_different_values_different_hash(self):
        h1 = compute_output_hash({"a": 1})
        h2 = compute_output_hash({"a": 2})
        assert h1 != h2

    def test_key_order_irrelevant(self):
        h1 = compute_output_hash({"a": 1, "b": 2})
        h2 = compute_output_hash({"b": 2, "a": 1})
        assert h1 == h2

    def test_length(self):
        h = compute_output_hash({"test": True})
        assert len(h) == 16

    def test_list_input(self):
        h = compute_output_hash([1, 2, 3])
        assert len(h) == 16


class TestStructureHash:
    def test_ignores_values(self):
        h1 = compute_structure_hash({"name": "Alice", "age": 30})
        h2 = compute_structure_hash({"name": "Bob", "age": 25})
        assert h1 == h2

    def test_different_keys_different_hash(self):
        h1 = compute_structure_hash({"name": "Alice"})
        h2 = compute_structure_hash({"title": "Alice"})
        assert h1 != h2

    def test_nested_structure(self):
        h1 = compute_structure_hash({"a": {"b": 1}})
        h2 = compute_structure_hash({"a": {"b": 999}})
        assert h1 == h2

    def test_different_nesting(self):
        h1 = compute_structure_hash({"a": {"b": 1}})
        h2 = compute_structure_hash({"a": 1})
        assert h1 != h2

    def test_list_structure(self):
        # Lists with same element types should match
        h1 = compute_structure_hash([{"name": "a"}])
        h2 = compute_structure_hash([{"name": "b"}])
        assert h1 == h2


class TestJsonStats:
    def test_dict_stats(self):
        data = {"a": 1, "b": {"c": 2}, "d": [1, 2, 3]}
        stats = compute_json_stats(data)
        assert stats["key_count"] == 3
        assert stats["max_depth"] >= 1

    def test_list_stats(self):
        data = [1, 2, 3]
        stats = compute_json_stats(data)
        assert stats["key_count"] == 0
        assert stats["total_elements"] == 3
        assert stats["array_lengths"] == [3]

    def test_empty_dict(self):
        stats = compute_json_stats({})
        assert stats["key_count"] == 0

    def test_nested_arrays(self):
        data = {"items": [1, 2], "nested": {"list": [3, 4, 5]}}
        stats = compute_json_stats(data)
        assert "array_lengths" in stats
        assert 2 in stats["array_lengths"]
        assert 3 in stats["array_lengths"]

    def test_scalar(self):
        stats = compute_json_stats("hello")
        assert stats["key_count"] == 0
        assert stats["total_elements"] == 1

"""Tests for MockDrift core engine."""
import json
import os
import tempfile
import pytest
from mockdrift import extract_schema, diff_schemas, health_score, load_fixture, scan_directory


def test_extract_primitives():
    assert extract_schema(42)["type"] == "integer"
    assert extract_schema("hi")["type"] == "string"
    assert extract_schema(3.14)["type"] == "number"
    assert extract_schema(True)["type"] == "boolean"
    assert extract_schema(None)["type"] == "null"


def test_extract_object():
    s = extract_schema({"id": 1, "name": "test", "active": True})
    assert s["type"] == "object"
    assert s["fields"]["id"]["type"] == "integer"
    assert s["fields"]["name"]["type"] == "string"
    assert s["fields"]["active"]["type"] == "boolean"


def test_extract_nested():
    s = extract_schema({"user": {"id": 1, "tags": ["a", "b"]}})
    assert s["fields"]["user"]["type"] == "object"
    assert s["fields"]["user"]["fields"]["tags"]["type"] == "array"
    assert s["fields"]["user"]["fields"]["tags"]["items"]["type"] == "string"


def test_extract_empty_array():
    s = extract_schema({"items": []})
    assert s["fields"]["items"]["type"] == "array"
    assert s["fields"]["items"]["items"]["type"] == "unknown"


def test_diff_no_drift():
    old = extract_schema({"id": 1, "name": "alice"})
    new = extract_schema({"id": 99, "name": "bob"})
    assert diff_schemas(old, new) == []


def test_diff_type_changed_int_to_string():
    """The Stripe scenario: charge.amount int -> string."""
    old = extract_schema({"charge": {"amount": 100, "currency": "usd"}})
    new = extract_schema({"charge": {"amount": "100", "currency": "usd"}})
    drifts = diff_schemas(old, new)
    assert len(drifts) == 1
    assert drifts[0]["path"] == "$.charge.amount"
    assert drifts[0]["kind"] == "type_changed"
    assert drifts[0]["old"] == "integer"
    assert drifts[0]["new"] == "string"
    assert drifts[0]["severity"] == "critical"


def test_diff_field_removed():
    """The internal service scenario: legacy_id silently removed."""
    old = extract_schema({"id": 1, "legacy_id": "abc", "name": "x"})
    new = extract_schema({"id": 1, "name": "x"})
    drifts = diff_schemas(old, new)
    removed = [d for d in drifts if d["kind"] == "field_removed"]
    assert len(removed) == 1
    assert removed[0]["path"] == "$.legacy_id"
    assert removed[0]["severity"] == "critical"


def test_diff_field_added():
    old = extract_schema({"id": 1})
    new = extract_schema({"id": 1, "metadata": {"version": 2}})
    drifts = diff_schemas(old, new)
    added = [d for d in drifts if d["kind"] == "field_added"]
    assert len(added) == 1
    assert added[0]["severity"] == "low"


def test_diff_nested_array_type_change():
    old = extract_schema({"tags": [1, 2, 3]})
    new = extract_schema({"tags": ["a", "b"]})
    drifts = diff_schemas(old, new)
    assert len(drifts) == 1
    assert drifts[0]["path"] == "$.tags[]"
    assert drifts[0]["kind"] == "type_changed"


def test_health_score_perfect():
    assert health_score([]) == 100


def test_health_score_degraded():
    drifts = [{"severity": "critical"}, {"severity": "low"}]
    assert health_score(drifts) == 67


def test_health_score_floor_at_zero():
    drifts = [{"severity": "critical"}] * 10
    assert health_score(drifts) == 0


def test_load_fixture_not_found():
    with pytest.raises(FileNotFoundError):
        load_fixture("/nonexistent/path/mock.json")


def test_load_fixture_valid():
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        json.dump({"id": 42, "status": "active"}, f)
        tmp = f.name
    try:
        data = load_fixture(tmp)
        assert data["id"] == 42
        assert data["status"] == "active"
    finally:
        os.unlink(tmp)


def test_scan_directory_filters_json():
    with tempfile.TemporaryDirectory() as d:
        for name in ["a.json", "b.json", "c.txt", "d.py"]:
            with open(os.path.join(d, name), "w") as f:
                json.dump({}, f)
        files = scan_directory(d)
        assert len(files) == 2
        assert all(f.endswith(".json") for f in files)


def test_scan_directory_invalid():
    with pytest.raises(NotADirectoryError):
        scan_directory("/nonexistent/dir")

"""MockDrift core engine — schema extraction, diffing, and health scoring."""
import json
from pathlib import Path
from typing import Any

SEVERITY_WEIGHT = {"critical": 30, "high": 15, "medium": 7, "low": 3}


def extract_schema(data: Any, path: str = "$") -> dict:
    """Recursively extract type schema from JSON-compatible data."""
    if data is None:
        return {"type": "null", "path": path}
    if isinstance(data, bool):
        return {"type": "boolean", "path": path}
    if isinstance(data, int):
        return {"type": "integer", "path": path}
    if isinstance(data, float):
        return {"type": "number", "path": path}
    if isinstance(data, str):
        return {"type": "string", "path": path}
    if isinstance(data, list):
        items = extract_schema(data[0], f"{path}[]") if data else {"type": "unknown", "path": f"{path}[]"}
        return {"type": "array", "path": path, "items": items}
    if isinstance(data, dict):
        fields = {}
        for k in sorted(data.keys()):
            fields[k] = extract_schema(data[k], f"{path}.{k}")
        return {"type": "object", "path": path, "fields": fields}
    return {"type": "unknown", "path": path}


def diff_schemas(old: dict, new: dict, path: str = "$") -> list:
    """Compare two schemas. Returns list of drift entries with severity."""
    drifts = []
    ot, nt = old.get("type"), new.get("type")
    if ot != nt:
        sev = "critical" if ot in ("integer", "string", "boolean", "number") else "high"
        return [{"path": path, "kind": "type_changed", "old": ot, "new": nt, "severity": sev}]
    if ot == "object":
        of, nf = old.get("fields", {}), new.get("fields", {})
        for k in of:
            if k not in nf:
                drifts.append({"path": f"{path}.{k}", "kind": "field_removed", "severity": "critical"})
            else:
                drifts.extend(diff_schemas(of[k], nf[k], f"{path}.{k}"))
        for k in nf:
            if k not in of:
                drifts.append({"path": f"{path}.{k}", "kind": "field_added", "severity": "low"})
    elif ot == "array":
        oi, ni = old.get("items", {}), new.get("items", {})
        if oi and ni:
            drifts.extend(diff_schemas(oi, ni, f"{path}[]"))
    return drifts


def health_score(drifts: list) -> int:
    """Mock health score 0-100. 100 means no drift."""
    penalty = sum(SEVERITY_WEIGHT.get(d.get("severity", "medium"), 7) for d in drifts)
    return max(0, 100 - penalty)


def load_fixture(filepath: str) -> Any:
    """Safely load a JSON fixture with size validation."""
    p = Path(filepath)
    if not p.exists():
        raise FileNotFoundError(f"Fixture not found: {filepath}")
    if p.stat().st_size > 10_485_760:
        raise ValueError(f"Fixture exceeds 10MB safety limit: {filepath}")
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def scan_directory(directory: str, pattern: str = "*.json") -> list:
    """Find all matching fixture files in directory tree."""
    p = Path(directory)
    if not p.is_dir():
        raise NotADirectoryError(f"Not a directory: {directory}")
    return sorted(str(f) for f in p.rglob(pattern) if f.is_file())


def probe_endpoint(url: str, headers: dict = None, timeout: int = 10) -> Any:
    """Fetch live API endpoint. Uses stdlib only — no third-party HTTP deps."""
    import urllib.request
    import ssl
    if not url.startswith(("https://", "http://")):
        raise ValueError(f"Invalid URL scheme — must be https:// or http://: {url}")
    req = urllib.request.Request(url, headers=headers or {})
    ctx = ssl.create_default_context()
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
        return json.loads(resp.read().decode("utf-8"))

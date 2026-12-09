"""Local demonstration audit log (append-only JSON Lines file).

This is a stand-in for the proposed production audit store (PostgreSQL with
retention and access controls). It records only input SUMMARIES and the
resulting recommendation; it never stores source code or diffs (the request
schema rejects unknown fields, so code cannot be submitted).
"""

from __future__ import annotations

import json
import os
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_DEFAULT_PATH = Path(__file__).resolve().parent.parent / "data" / "audit_log.jsonl"
_lock = threading.Lock()

STORE_DESCRIPTION = (
    "Local demonstration store: JSON Lines file on this machine. "
    "Proposed production store: PostgreSQL (not implemented in this prototype)."
)


def audit_path() -> Path:
    return Path(os.environ.get("RI_AUDIT_PATH", _DEFAULT_PATH))


def summarise_input(req: dict[str, Any], decision_payload: dict[str, Any]) -> dict[str, Any]:
    """Build a code-free summary of the inputs for the audit record."""
    return {
        "title": req["title"],
        "component_area": req.get("component_area", ""),
        "lines_changed": req["lines_changed"],
        "files_affected": req["files_affected"],
        "static_analysis_warnings": req["static_analysis_warnings"],
        "sensitive_component": req["sensitive_component"],
        "ci_status": req["ci_status"],
        "risk_index": decision_payload["risk_index"],
        "risk_index_valid": decision_payload["risk_index_valid"],
        "ai_output_valid": decision_payload["ai_output_valid"],
        "ai_verdict": decision_payload["ai_verdict"],
        "ai_severity_counts": decision_payload["ai_severity_counts"],
    }


def append(record: dict[str, Any]) -> dict[str, Any]:
    record = {"id": uuid.uuid4().hex[:12], "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"), **record}
    path = audit_path()
    with _lock:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record) + "\n")
    return record


def read(limit: int = 200) -> list[dict[str, Any]]:
    path = audit_path()
    if not path.exists():
        return []
    with _lock:
        lines = path.read_text(encoding="utf-8").splitlines()
    records = []
    for line in lines:
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError:
            continue  # skip a corrupted line rather than fail the whole view
    return list(reversed(records))[:limit]


def clear() -> None:
    with _lock:
        audit_path().unlink(missing_ok=True)

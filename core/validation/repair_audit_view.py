"""UI-neutral audit timeline helpers for ANNE or other review interfaces."""
from __future__ import annotations

from typing import Any

from core.validation.repair_audit_log import RepairAuditLog


_EVENT_LABELS = {
    "review_prepared": "Engineering review prepared",
    "action_approved": "Human action approval recorded",
    "candidate_revalidated": "Candidate result revalidated",
}


def build_repair_audit_timeline(
    audit_log: RepairAuditLog,
    workflow_id: str,
) -> dict[str, Any]:
    """Return a presentation-ready timeline plus integrity status for one workflow."""
    if not isinstance(workflow_id, str) or not workflow_id.strip():
        raise ValueError("workflow_id must be a non-empty string")
    events = audit_log.list_events(workflow_id.strip())
    integrity = audit_log.verify_chain()
    timeline = []
    for event in events:
        metadata = event["metadata"]
        timeline.append({
            "event_id": event["event_id"],
            "event_type": event["event_type"],
            "label": _EVENT_LABELS.get(event["event_type"], "Workflow event"),
            "timestamp_utc": event["created_at_utc"],
            "actor": event["actor"],
            "details": metadata,
            "payload_digest_available": bool(event["payload_sha256"]),
            "event_hash": event["event_hash"],
        })
    last = timeline[-1] if timeline else None
    return {
        "workflow_id": workflow_id.strip(),
        "event_count": len(timeline),
        "timeline": timeline,
        "integrity": integrity,
        "integrity_label": "Audit chain verified" if integrity["valid"] else "Audit integrity check failed",
        "last_event": last,
        "engineering_signoff_complete": bool(
            last
            and last["event_type"] == "candidate_revalidated"
            and last["details"].get("engineering_signoff_complete") is True
        ),
        "note": (
            "Hash-chain verification detects recorded changes but is not tamper-proof "
            "against an administrator who can rewrite the database and recompute hashes."
        ),
    }

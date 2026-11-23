"""Explicit human-approval and candidate revalidation workflow.

This module records an approval decision and validates a separately supplied
candidate result. It does not edit the original result or apply repair actions.
"""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import uuid
from typing import Any

from core.validation.repair_advisor import propose_engineering_repairs
from core.validation.engineering_diagnostics import analyze_engineering_result


def _canonical_digest(value: Any) -> str:
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def prepare_repair_review(result: dict[str, Any]) -> dict[str, Any]:
    """Create an immutable-by-convention review packet from a calculation result."""
    packet = propose_engineering_repairs(result)
    packet["review_id"] = str(uuid.uuid4())
    packet["source_result_sha256"] = _canonical_digest(result)
    packet["review_created_at_utc"] = datetime.now(timezone.utc).isoformat()
    packet["workflow_version"] = "1.1"
    packet["approval_instruction"] = (
        "A human reviewer must select an offered action and supply reviewer identity. "
        "Approval alone does not execute or alter a repair."
    )
    return packet


def approve_repair_option(
    review_packet: dict[str, Any],
    *,
    issue_code: str,
    action: str,
    reviewer: str,
    rationale: str,
) -> dict[str, Any]:
    """Record an explicit approval for one listed option; never execute it."""
    if not isinstance(review_packet, dict):
        raise ValueError("review_packet must be a dictionary")
    if not isinstance(reviewer, str) or not reviewer.strip():
        raise ValueError("reviewer must be a non-empty string")
    if not isinstance(rationale, str) or not rationale.strip():
        raise ValueError("rationale must be a non-empty string")
    if not isinstance(issue_code, str) or not issue_code.strip():
        raise ValueError("issue_code must be a non-empty string")
    if not isinstance(action, str) or not action.strip():
        raise ValueError("action must be a non-empty string")

    packet = deepcopy(review_packet)
    for proposal in packet.get("proposals", []):
        if proposal.get("issue_code") != issue_code:
            continue
        offered = [option.get("action") for option in proposal.get("options", [])]
        if action not in offered:
            raise ValueError("action is not an offered option for this issue")
        proposal["selection_status"] = "approved_for_human_execution"
        proposal["approved_action"] = action
        proposal["applied"] = False
        proposal["approval"] = {
            "approval_id": str(uuid.uuid4()),
            "review_id": packet.get("review_id"),
            "source_result_sha256": packet.get("source_result_sha256"),
            "reviewer": reviewer.strip(),
            "rationale": rationale.strip(),
            "approved_at_utc": datetime.now(timezone.utc).isoformat(),
        }
        packet["workflow_status"] = "approved_action_awaiting_candidate"
        packet["last_approval"] = {
            "issue_code": issue_code,
            "action": action,
            "reviewer": reviewer.strip(),
        }
        packet["note"] = (
            "Approval authorizes a human to prepare a separate candidate; "
            "the software has not applied any change."
        )
        return packet
    raise ValueError("no repair proposal found for issue_code")


def revalidate_candidate(
    review_packet: dict[str, Any],
    candidate_result: dict[str, Any],
    *,
    reviewer: str,
    change_summary: str,
) -> dict[str, Any]:
    """Validate a reviewer-prepared candidate and return a before/after review record."""
    if not isinstance(review_packet, dict):
        raise ValueError("review_packet must be a dictionary")
    if not isinstance(candidate_result, dict):
        raise ValueError("candidate_result must be a dictionary")
    if not isinstance(reviewer, str) or not reviewer.strip():
        raise ValueError("reviewer must be a non-empty string")
    if not isinstance(change_summary, str) or not change_summary.strip():
        raise ValueError("change_summary must be a non-empty string")

    review_id = review_packet.get("review_id")
    source_digest = review_packet.get("source_result_sha256")
    if not isinstance(review_id, str) or not review_id.strip() or not isinstance(source_digest, str) or not source_digest.strip():
        raise ValueError("review packet is missing its review identity or source digest")
    approvals = [
        proposal for proposal in review_packet.get("proposals", [])
        if proposal.get("approved_action") and proposal.get("approval")
    ]
    if any(
        proposal["approval"].get("review_id") != review_id
        or proposal["approval"].get("source_result_sha256") != source_digest
        for proposal in approvals
    ):
        raise ValueError("approval record does not match this review packet")
    if not approvals:
        raise ValueError("candidate revalidation requires at least one recorded human approval")

    candidate = deepcopy(candidate_result)
    analysis = analyze_engineering_result(candidate)
    return {
        "workflow_status": "candidate_revalidated" if analysis["validation"]["valid"] else "candidate_rejected_pending_review",
        "review_id": review_id,
        "revalidation_id": str(uuid.uuid4()),
        "source_result_sha256": source_digest,
        "candidate_result_sha256": _canonical_digest(candidate),
        "candidate_matches_source": _canonical_digest(candidate) == source_digest,
        "reviewer": reviewer.strip(),
        "change_summary": change_summary.strip(),
        "approved_actions": [
            {
                "approval_id": proposal["approval"]["approval_id"],
                "issue_code": proposal["issue_code"],
                "action": proposal["approved_action"],
                "approved_by": proposal["approval"]["reviewer"],
                "approval_rationale": proposal["approval"]["rationale"],
            }
            for proposal in approvals
        ],
        "candidate_validation": analysis["validation"],
        "candidate_diagnostics": analysis["diagnostics"],
        "candidate_result": candidate,
        "candidate_accepted": bool(analysis["validation"]["valid"]),
        "original_result_modified": False,
        "repair_executed_by_software": False,
        "engineering_signoff_complete": False,
        "note": (
            "Passing software validation is not engineering approval. "
            "A qualified reviewer must still verify physical design assumptions and sign off."
        ),
    }

"""Opt-in orchestration that couples repair workflow steps to a persistent audit log."""
from __future__ import annotations

import uuid
from typing import Any

from core.validation.repair_audit_log import RepairAuditLog
from core.validation.repair_workflow import (
    approve_repair_option,
    prepare_repair_review,
    revalidate_candidate,
)



class AuditedRepairWorkflow:
    """Run review/approval/revalidation and persist a minimal audit trail.

    This is opt-in; the existing pure workflow functions remain available.
    """

    def __init__(self, audit_log: RepairAuditLog, workflow_id: str | None = None):
        self.audit_log = audit_log
        self.workflow_id = workflow_id or str(uuid.uuid4())

    def prepare(self, result: dict[str, Any]) -> dict[str, Any]:
        packet = prepare_repair_review(result)
        self.audit_log.append_event(
            workflow_id=self.workflow_id,
            event_type="review_prepared",
            actor="system",
            metadata={"review_id": packet["review_id"], "source_result_sha256": packet["source_result_sha256"], "proposal_count": packet["proposal_count"], "workflow_version": packet["workflow_version"]},
            payload=result,
        )
        return packet

    def approve(
        self,
        packet: dict[str, Any],
        *,
        issue_code: str,
        action: str,
        reviewer: str,
        rationale: str,
    ) -> dict[str, Any]:
        approved = approve_repair_option(
            packet,
            issue_code=issue_code,
            action=action,
            reviewer=reviewer,
            rationale=rationale,
        )
        self.audit_log.append_event(
            workflow_id=self.workflow_id,
            event_type="action_approved",
            actor=reviewer.strip(),
            metadata={
                "review_id": approved["review_id"],
                "source_result_sha256": approved["source_result_sha256"],
                "issue_code": issue_code,
                "action": action,
                "rationale": rationale.strip(),
            },
            payload=approved,
        )
        return approved

    def revalidate(
        self,
        packet: dict[str, Any],
        candidate_result: dict[str, Any],
        *,
        reviewer: str,
        change_summary: str,
    ) -> dict[str, Any]:
        result = revalidate_candidate(
            packet,
            candidate_result,
            reviewer=reviewer,
            change_summary=change_summary,
        )
        self.audit_log.append_event(
            workflow_id=self.workflow_id,
            event_type="candidate_revalidated",
            actor=reviewer.strip(),
            metadata={
                "review_id": result["review_id"],
                "source_result_sha256": result["source_result_sha256"],
                "candidate_result_sha256": result["candidate_result_sha256"],
                "candidate_matches_source": result["candidate_matches_source"],
                "candidate_accepted": result["candidate_accepted"],
                "change_summary": change_summary.strip(),
                "engineering_signoff_complete": False,
            },
            payload=candidate_result,
        )
        return result

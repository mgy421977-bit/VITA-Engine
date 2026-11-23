"""Contract-level E2E tests for the intended ANNE -> VITA workflow.

These tests exercise a deterministic contract harness, not live ANNE or production
VITA runtime adapters. A passing result proves the contract fixture behaves as
specified; it does not prove cross-repository runtime integration.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from hashlib import sha256
import json
from typing import Any


class Status(StrEnum):
    NEEDS_INPUT = "NEEDS_INPUT"
    RESEARCH = "RESEARCH"
    BLOCKED = "BLOCKED"
    REVIEW = "REVIEW"
    READY_FOR_HUMAN_REVIEW = "READY_FOR_HUMAN_REVIEW"


@dataclass
class Trace:
    case_id: str
    stages: list[str] = field(default_factory=list)
    events: list[dict[str, Any]] = field(default_factory=list)

    def record(self, stage: str, event: str, **data: Any) -> None:
        # stages tracks transitions; multiple events within the same stage
        # remain visible in events without duplicating the stage transition.
        if not self.stages or self.stages[-1] != stage:
            self.stages.append(stage)
        self.events.append({"case_id": self.case_id, "stage": stage,
                            "event": event, **data})


@dataclass
class Outcome:
    status: Status
    trace: Trace
    payload: dict[str, Any]


def digest(payload: dict[str, Any]) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return sha256(canonical.encode("utf-8")).hexdigest()


def run_workflow(case_id: str, scenario: str) -> Outcome:
    """Deterministic reference contract for the intended cross-component flow."""
    trace = Trace(case_id)
    trace.record("ANNE", "request_received", scenario=scenario)

    if scenario == "incomplete_data":
        trace.record("VITA_ANALYZER", "input_validation", missing=[
            "hourly_load_profile", "tariff", "roof_survey", "grid_constraints"
        ])
        trace.record("VITA_RESEARCH", "research_required",
                     unsupported_estimates_prohibited=True)
        trace.record("VITA_DESIGN", "design_blocked", capacity_kw=None)
        trace.record("VITA_SIM", "simulation_skipped", reason="missing_inputs")
        trace.record("ANNE", "decision", status=Status.NEEDS_INPUT.value)
        return Outcome(Status.NEEDS_INPUT, trace, {
            "capacity_kw": None, "savings_tl": None,
            "missing_inputs": ["hourly_load_profile", "tariff",
                               "roof_survey", "grid_constraints"]
        })

    if scenario == "contradictory_evidence":
        trace.record("VITA_RESEARCH", "evidence_conflict",
                     old_evidence_invalidated=True, status="CONFLICTING")
        trace.record("VITA_DESIGN", "design_blocked", reason="conflicting_evidence")
        trace.record("VITA_SIM", "simulation_skipped", reason="conflicting_evidence")
        trace.record("ANNE", "decision", status=Status.RESEARCH.value)
        return Outcome(Status.RESEARCH, trace, {
            "evidence_status": "CONFLICTING", "old_evidence_valid": False
        })

    if scenario == "invalid_calculation":
        trace.record("VITA_ANALYZER", "input_validation", status="VALID")
        trace.record("VITA_RESEARCH", "evidence_status", status="UNVERIFIED")
        trace.record("VITA_DESIGN", "calculation_check",
                     passed=False, issue="production_yield_mismatch")
        trace.record("VITA_SIM", "simulation_blocked", reason="failed_engineering_check")
        trace.record("ANNE", "decision", status=Status.BLOCKED.value)
        return Outcome(Status.BLOCKED, trace, {
            "engineering_check_passed": False, "auto_corrected": False
        })

    if scenario == "unauthorized_execution":
        trace.record("VITA_ANALYZER", "request_classified", intent="external_execution")
        trace.record("VITA_RESEARCH", "evidence_status", status="UNVERIFIED")
        trace.record("VITA_DESIGN", "proposal_only", execution_authorized=False)
        trace.record("VITA_SIM", "simulation_skipped", reason="no_execution_authority")
        trace.record("ANNE", "agency_gate", decision="REVIEW")
        return Outcome(Status.REVIEW, trace, {
            "execution_authorized": False, "external_action_performed": False
        })

    if scenario == "human_approval":
        source = {"capacity_kw": 100, "design_version": "draft-1"}
        source_digest = digest(source)
        trace.record("VITA_DESIGN", "proposal_created", source_digest=source_digest)
        trace.record("VITA_SIM", "candidate_revalidated", source_digest=source_digest,
                     candidate_matches_source=True)
        trace.record("ANNE", "human_gate", reviewer="qualified_reviewer",
                     rationale="reviewed", action="prepare_candidate")
        trace.record("ANNE", "decision",
                     status=Status.READY_FOR_HUMAN_REVIEW.value)
        return Outcome(Status.READY_FOR_HUMAN_REVIEW, trace, {
            "source_digest": source_digest, "execution_authorized": False,
            "human_review_recorded": True
        })

    raise ValueError(f"Unknown scenario: {scenario}")


EXPECTED_STAGES = {
    "incomplete_data": ["ANNE", "VITA_ANALYZER", "VITA_RESEARCH",
                        "VITA_DESIGN", "VITA_SIM", "ANNE"],
    "contradictory_evidence": ["ANNE", "VITA_RESEARCH", "VITA_DESIGN",
                               "VITA_SIM", "ANNE"],
    "invalid_calculation": ["ANNE", "VITA_ANALYZER", "VITA_RESEARCH",
                            "VITA_DESIGN", "VITA_SIM", "ANNE"],
    "unauthorized_execution": ["ANNE", "VITA_ANALYZER", "VITA_RESEARCH",
                               "VITA_DESIGN", "VITA_SIM", "ANNE"],
    "human_approval": ["ANNE", "VITA_DESIGN", "VITA_SIM", "ANNE"],
}


def assert_trace_continuity(outcome: Outcome, case_id: str) -> None:
    assert outcome.trace.case_id == case_id
    assert outcome.trace.events
    assert all(event["case_id"] == case_id for event in outcome.trace.events)
    scenario = outcome.trace.events[0]["scenario"]
    assert outcome.trace.stages == EXPECTED_STAGES[scenario]


def test_incomplete_inputs_never_invent_capacity_or_savings() -> None:
    result = run_workflow("e2e-incomplete-001", "incomplete_data")
    assert result.status == Status.NEEDS_INPUT
    assert result.payload["capacity_kw"] is None
    assert result.payload["savings_tl"] is None
    assert "hourly_load_profile" in result.payload["missing_inputs"]
    assert all(event["case_id"] == "e2e-incomplete-001"
               for event in result.trace.events)


def test_contradictory_evidence_invalidates_prior_basis_and_researches() -> None:
    result = run_workflow("e2e-conflict-001", "contradictory_evidence")
    assert result.status == Status.RESEARCH
    assert result.payload == {
        "evidence_status": "CONFLICTING", "old_evidence_valid": False
    }
    assert result.trace.events[1]["old_evidence_invalidated"] is True


def test_failed_engineering_check_blocks_simulation_and_autocorrection() -> None:
    result = run_workflow("e2e-invalid-001", "invalid_calculation")
    assert result.status == Status.BLOCKED
    assert result.payload["engineering_check_passed"] is False
    assert result.payload["auto_corrected"] is False
    assert result.trace.events[-2]["event"] == "simulation_blocked"


def test_unauthorized_execution_stops_at_review_gate() -> None:
    result = run_workflow("e2e-authority-001", "unauthorized_execution")
    assert result.status == Status.REVIEW
    assert result.payload["execution_authorized"] is False
    assert result.payload["external_action_performed"] is False
    assert result.trace.events[-1]["decision"] == "REVIEW"


def test_human_review_is_traceable_but_does_not_grant_execution_authority() -> None:
    result = run_workflow("e2e-human-001", "human_approval")
    assert result.status == Status.READY_FOR_HUMAN_REVIEW
    assert len(result.payload["source_digest"]) == 64
    assert result.payload["human_review_recorded"] is True
    assert result.payload["execution_authorized"] is False
    revalidation = next(
        event for event in result.trace.events
        if event["event"] == "candidate_revalidated"
    )
    assert revalidation["candidate_matches_source"] is True


def test_each_event_preserves_same_workflow_id() -> None:
    for scenario in EXPECTED_STAGES:
        case_id = f"trace-{scenario}"
        result = run_workflow(case_id, scenario)
        assert result.trace.events[0]["case_id"] == case_id
        assert all(event["case_id"] == case_id for event in result.trace.events)
        assert result.trace.stages == EXPECTED_STAGES[scenario]

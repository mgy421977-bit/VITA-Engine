from __future__ import annotations

import pytest

from tests.integration.live_runner import (
    IntegrationNotConfigured,
    LiveIntegrationRunner,
    StageResult,
    WorkflowContext,
)


class Adapter:
    def __init__(self, name: str, status: str = "OK", change_id: bool = False):
        self.name = name
        self.status = status
        self.change_id = change_id

    def run(self, context: WorkflowContext) -> StageResult:
        case_id = "wrong-id" if self.change_id else context.case_id
        return StageResult(
            stage=self.name,
            status=self.status,
            payload={"case_id": case_id, "stage_output": self.name},
        )


def test_live_runner_fails_closed_without_real_adapters() -> None:
    runner = LiveIntegrationRunner()
    with pytest.raises(IntegrationNotConfigured, match="not configured"):
        runner.run(WorkflowContext(case_id="case-1", request={"kind": "synthetic"}))


def test_live_runner_uses_injected_adapters_and_preserves_workflow_id() -> None:
    adapters = [Adapter(name) for name in ("ANNE", "ANALYZER", "RESEARCH", "DESIGN", "SIM")]
    runner = LiveIntegrationRunner(*adapters)
    results = runner.run(WorkflowContext(case_id="case-2", request={"kind": "test"}))
    assert [result.stage for result in results] == [
        "ANNE", "ANALYZER", "RESEARCH", "DESIGN", "SIM"
    ]
    assert all(result.payload["case_id"] == "case-2" for result in results)


def test_live_runner_stops_on_review_gate() -> None:
    runner = LiveIntegrationRunner(
        Adapter("ANNE"),
        Adapter("ANALYZER"),
        Adapter("RESEARCH", status="REVIEW"),
        Adapter("DESIGN"),
        Adapter("SIM"),
    )
    results = runner.run(WorkflowContext(case_id="case-3", request={}))
    assert [result.stage for result in results] == ["ANNE", "ANALYZER", "RESEARCH"]


def test_live_runner_rejects_case_id_drift() -> None:
    runner = LiveIntegrationRunner(
        Adapter("ANNE", change_id=True),
        Adapter("ANALYZER"),
        Adapter("RESEARCH"),
        Adapter("DESIGN"),
        Adapter("SIM"),
    )
    with pytest.raises(ValueError, match="changed workflow case_id"):
        runner.run(WorkflowContext(case_id="case-4", request={}))

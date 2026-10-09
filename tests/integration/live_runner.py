"""Adapter seam for progressively replacing the synthetic ANNE/VITA contract.

A live integration runner must inject real implementations. This module deliberately
does not instantiate mock components by default or claim that the repos are connected.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass(frozen=True)
class WorkflowContext:
    case_id: str
    request: dict[str, Any]
    evidence: list[dict[str, Any]] = field(default_factory=list)
    design: dict[str, Any] | None = None
    simulation: dict[str, Any] | None = None
    decision: dict[str, Any] | None = None


@dataclass(frozen=True)
class StageResult:
    stage: str
    status: str
    payload: dict[str, Any]
    events: tuple[dict[str, Any], ...] = ()


class StageAdapter(Protocol):
    """One real stage adapter; implementations must preserve case_id."""

    name: str

    def run(self, context: WorkflowContext) -> StageResult: ...


class IntegrationNotConfigured(RuntimeError):
    """Raised when live runtime adapters have not been supplied."""


@dataclass
class LiveIntegrationRunner:
    """Orchestrate explicitly injected real adapters; never silently use fixtures."""

    anne: StageAdapter | None = None
    analyzer: StageAdapter | None = None
    research: StageAdapter | None = None
    design: StageAdapter | None = None
    simulation: StageAdapter | None = None

    def validate_configuration(self) -> None:
        missing = [
            name for name in ("anne", "analyzer", "research", "design", "simulation")
            if getattr(self, name) is None
        ]
        if missing:
            raise IntegrationNotConfigured(
                "Live ANNE/VITA integration is not configured; missing adapters: "
                + ", ".join(missing)
            )

    def run(self, context: WorkflowContext) -> list[StageResult]:
        self.validate_configuration()
        results: list[StageResult] = []
        current = context
        for attribute in ("anne", "analyzer", "research", "design", "simulation"):
            adapter = getattr(self, attribute)
            assert adapter is not None  # configuration validated above
            result = adapter.run(current)
            if result.payload.get("case_id", context.case_id) != context.case_id:
                raise ValueError(f"{adapter.name} changed workflow case_id")
            results.append(result)
            current = WorkflowContext(
                case_id=context.case_id,
                request=current.request,
                evidence=result.payload.get("evidence", current.evidence),
                design=result.payload.get("design", current.design),
                simulation=result.payload.get("simulation", current.simulation),
                decision=result.payload.get("decision", current.decision),
            )
            if result.status in {"NEEDS_INPUT", "RESEARCH", "BLOCKED", "REVIEW"}:
                break
        return results

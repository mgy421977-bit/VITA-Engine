"""Unified energy-transition assessment domain model.

The assessment is an auditable container that lets existing VITA modules feed
one transition view. It deliberately separates measured inputs, calculated
values, opportunities, scenarios, regulatory pre-assessments, and roadmap
actions. Missing data stays missing; the engine does not invent savings,
CAPEX, ROI, or regulatory conformity.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

Status = Literal["AVAILABLE", "MISSING", "ESTIMATED", "REVIEW_REQUIRED"]
ScenarioLevel = Literal["LOW", "BALANCED", "HIGH"]
OpportunityType = Literal[
    "GES", "BESS", "EV", "EFFICIENCY", "ELECTRIFICATION",
    "WATER", "CARBON", "MICROGRID", "HYBRID", "OTHER",
]


@dataclass(frozen=True)
class EvidenceRef:
    evidence_id: str
    source: str
    source_url: str = ""
    observed_at: str = ""
    status: Literal["VERIFIED", "UNVERIFIED", "MISSING"] = "UNVERIFIED"
    note: str = ""


@dataclass(frozen=True)
class Baseline:
    annual_energy_kwh: float | None
    total_tep: float
    scope_1_tco2e: float | None
    scope_2_tco2e: float | None
    data_status: Status
    warnings: tuple[str, ...] = ()


@dataclass(frozen=True)
class RegulatoryStatus:
    rule_results: tuple[dict[str, Any], ...] = ()
    taxonomy_status: str = "UNKNOWN"
    ets_status: str = "UNKNOWN"
    notes: tuple[str, ...] = ()


@dataclass(frozen=True)
class Opportunity:
    opportunity_id: str
    type: OpportunityType
    title: str
    status: Literal["CANDIDATE", "ASSESSED", "BLOCKED"] = "CANDIDATE"
    rationale: str = ""
    required_inputs: tuple[str, ...] = ()
    evidence_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    level: ScenarioLevel
    title: str
    opportunity_ids: tuple[str, ...] = ()
    capex_try: float | None = None
    annual_opex_try: float | None = None
    annual_energy_saving_kwh: float | None = None
    annual_cost_saving_try: float | None = None
    annual_co2_reduction_tco2e: float | None = None
    payback_years: float | None = None
    npv_try: float | None = None
    status: Literal["PRELIMINARY", "CALCULATED", "MISSING_DATA"] = "PRELIMINARY"
    notes: tuple[str, ...] = ()


@dataclass(frozen=True)
class Feasibility:
    technical_status: Literal["READY", "PARTIAL", "BLOCKED"]
    financial_status: Literal["READY", "PARTIAL", "BLOCKED"]
    regulatory_status: Literal["READY", "PARTIAL", "BLOCKED"]
    missing_inputs: tuple[str, ...] = ()
    assumptions: tuple[str, ...] = ()


@dataclass
class EnergyTransitionAssessment:
    company_id: str
    reporting_period: str
    baseline: Baseline
    regulatory: RegulatoryStatus
    opportunities: list[Opportunity] = field(default_factory=list)
    scenarios: list[Scenario] = field(default_factory=list)
    feasibility: Feasibility | None = None
    roadmap: list[dict[str, Any]] = field(default_factory=list)
    evidence: list[EvidenceRef] = field(default_factory=list)
    calculation_run_id: str = ""
    engine_version: str = "VITA-ETA-1.0"

    def to_dict(self) -> dict[str, Any]:
        return {
            "company_id": self.company_id,
            "reporting_period": self.reporting_period,
            "baseline": self.baseline.__dict__,
            "regulatory": self.regulatory.__dict__,
            "opportunities": [item.__dict__ for item in self.opportunities],
            "scenarios": [item.__dict__ for item in self.scenarios],
            "feasibility": self.feasibility.__dict__ if self.feasibility else None,
            "roadmap": self.roadmap,
            "evidence": [item.__dict__ for item in self.evidence],
            "calculation_run_id": self.calculation_run_id,
            "engine_version": self.engine_version,
        }

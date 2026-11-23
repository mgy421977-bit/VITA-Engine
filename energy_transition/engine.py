"""Deterministic orchestrator for energy-transition assessments.

V1 composes the existing compliance/TEP/emissions boundaries and produces a
single auditable assessment. It does not manufacture project economics or
technical sizing when required inputs are absent.
"""
from __future__ import annotations

from compliance.assessment_service import AssessmentService
from compliance.emission_engine import EmissionEngine
from compliance.models import CompanyProfile
from .models import (
    Baseline,
    EnergyTransitionAssessment,
    Feasibility,
    Opportunity,
    RegulatoryStatus,
    Scenario,
)


class EnergyTransitionEngine:
    VERSION = "VITA-ETA-1.0"

    def __init__(
        self,
        assessment_service: AssessmentService | None = None,
        emission_engine: EmissionEngine | None = None,
    ) -> None:
        self.assessment_service = assessment_service or AssessmentService()
        self.emission_engine = emission_engine or EmissionEngine()

    def assess(
        self,
        company: CompanyProfile,
        reporting_period: str,
        *,
        electricity_connection: str = "distribution",
    ) -> EnergyTransitionAssessment:
        report = self.assessment_service.assess(company, reporting_period)

        electricity_items = tuple(
            item
            for item in company.energy
            if item.source.lower() in {"electricity", "elektrik"}
            and item.unit.lower() == "kwh"
        )
        # Distinguish an observed zero from absent electricity data.
        annual_kwh = (
            sum(item.quantity for item in electricity_items)
            if electricity_items
            else None
        )

        # Missing electricity activity is unknown, not zero emissions.
        scope_2: float | None = 0.0 if electricity_items else None
        scope_2_warnings: list[str] = []
        year = int(reporting_period)
        for item in electricity_items:
            try:
                scope_2 += self.emission_engine.calculate_scope_2_electricity(
                    item, year, electricity_connection
                )
            except ValueError as exc:
                scope_2 = None
                scope_2_warnings.append(str(exc))
                break

        opportunities = self._candidate_opportunities(company, annual_kwh)
        missing_inputs = self._missing_inputs(company, annual_kwh, scope_2)
        baseline = Baseline(
            annual_energy_kwh=annual_kwh,
            total_tep=report.total_tep,
            scope_1_tco2e=None,
            scope_2_tco2e=scope_2,
            data_status="AVAILABLE" if not missing_inputs else "MISSING",
            warnings=tuple(scope_2_warnings),
        )
        regulatory = RegulatoryStatus(
            rule_results=tuple(item.__dict__ for item in report.rule_results),
            ets_status=next(
                (item.status for item in report.rule_results if item.rule_id == "TR-ETS-SCOPE-REVIEW"),
                "UNKNOWN",
            ),
            notes=("Regulatory outputs are pre-assessments and require formal review where stated.",),
        )
        scenarios = self._scenarios(opportunities)
        feasibility = Feasibility(
            technical_status="PARTIAL" if missing_inputs else "READY",
            financial_status="BLOCKED",
            regulatory_status="PARTIAL" if report.has_unknowns else "READY",
            missing_inputs=tuple(missing_inputs + ["project CAPEX/OPEX inputs for financial calculation"]),
            assumptions=("No energy-saving, CAPEX, OPEX, payback or NPV value is invented without a validated calculation module.",),
        )
        roadmap = self._roadmap(opportunities, feasibility)

        return EnergyTransitionAssessment(
            company_id=company.company_id,
            reporting_period=reporting_period,
            baseline=baseline,
            regulatory=regulatory,
            opportunities=opportunities,
            scenarios=scenarios,
            feasibility=feasibility,
            roadmap=roadmap,
            calculation_run_id=report.calculation_run_id,
            engine_version=self.VERSION,
        )

    @staticmethod
    def _candidate_opportunities(company: CompanyProfile, annual_kwh: float | None) -> list[Opportunity]:
        opportunities = [
            Opportunity("OPP-GES", "GES", "Güneş enerjisi üretimi", rationale="Elektrik tüketimi mevcutsa teknik GES ön değerlendirmesi yapılabilir.", required_inputs=("location", "load_profile", "available_area")),
            Opportunity("OPP-BESS", "BESS", "Enerji depolama", rationale="Yük profili ve talep/şebeke davranışı doğrulanırsa BESS senaryosu değerlendirilebilir.", required_inputs=("load_profile", "tariff", "grid_constraints")),
            Opportunity("OPP-EFF", "EFFICIENCY", "Enerji verimliliği", rationale="Baz tüketim ve proses verileriyle verimlilik fırsatları taranabilir.", required_inputs=("process_loads", "metering")),
            Opportunity("OPP-EV", "EV", "Elektrikli mobilite", rationale="Filo/araç ve kullanım verileri mevcutsa şarj altyapısı değerlendirilebilir.", required_inputs=("vehicle_fleet", "daily_mileage")),
            Opportunity("OPP-WATER", "WATER", "Su verimliliği ve geri kazanım", rationale="Su tüketim noktaları ve kalite verileriyle değerlendirilmelidir.", required_inputs=("water_balance", "water_quality")),
            Opportunity("OPP-CARBON", "CARBON", "Karbon azaltım programı", rationale="Scope 1/2 ve kaynak verileriyle emisyon azaltım fırsatları bağlanabilir.", required_inputs=("emission_factors", "activity_data")),
        ]
        if annual_kwh is None:
            return [item for item in opportunities if item.type != "GES"] + [
                Opportunity("OPP-GES", "GES", "Güneş enerjisi üretimi", status="BLOCKED", rationale="Elektrik tüketimi kWh olarak mevcut değil.", required_inputs=("annual_electricity_kwh", "location", "load_profile"))
            ]
        return opportunities

    @staticmethod
    def _scenarios(opportunities: list[Opportunity]) -> list[Scenario]:
        ids = tuple(item.opportunity_id for item in opportunities if item.status != "BLOCKED")
        return [
            Scenario("SCN-LOW", "LOW", "Düşük yatırım senaryosu", opportunity_ids=ids[:2], status="MISSING_DATA"),
            Scenario("SCN-BALANCED", "BALANCED", "Dengeli dönüşüm senaryosu", opportunity_ids=ids[:4], status="MISSING_DATA"),
            Scenario("SCN-HIGH", "HIGH", "Yüksek dönüşüm senaryosu", opportunity_ids=ids, status="MISSING_DATA"),
        ]

    @staticmethod
    def _missing_inputs(company: CompanyProfile, annual_kwh: float | None, scope_2: float | None) -> list[str]:
        missing: list[str] = []
        if annual_kwh is None:
            missing.append("annual_electricity_kwh")
        if annual_kwh is not None and scope_2 is None:
            missing.append("validated_scope_2_emission_factor")
        if company.annual_emissions_tco2e is None:
            missing.append("annual_emissions_tco2e")
        return missing

    @staticmethod
    def _roadmap(opportunities: list[Opportunity], feasibility: Feasibility) -> list[dict[str, object]]:
        return [
            {
                "phase": "0-30_days",
                "title": "Veri ve ölçüm tabanını doğrula",
                "actions": ["elektrik/yakıt faturaları", "ölçüm noktaları", "tesis alanı", "yük profili", "emisyon verileri"],
                "status": "READY" if not feasibility.missing_inputs else "INPUT_REQUIRED",
            },
            {
                "phase": "30-90_days",
                "title": "Teknik fırsatları fizibiliteye çevir",
                "actions": [item.title for item in opportunities],
                "status": "PRELIMINARY",
            },
            {
                "phase": "90-180_days",
                "title": "Senaryoları ekonomik ve teknik olarak hesapla",
                "actions": ["CAPEX", "OPEX", "enerji etkisi", "CO2e etkisi", "payback", "NPV"],
                "status": "CALCULATION_REQUIRED",
            },
            {
                "phase": "180_days_plus",
                "title": "Uygulama ve izleme",
                "actions": ["procurement", "implementation", "measurement", "verification"],
                "status": "ROADMAP",
            },
        ]

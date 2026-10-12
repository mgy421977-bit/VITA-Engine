""""Deterministic carbon and green-taxonomy screening core for VITA-Engine.

This module produces preliminary decision support only. It does not issue legal,
regulatory, assurance, or taxonomy-alignment opinions. Criteria must be reviewed
by qualified experts and configured from the applicable framework version.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date
from typing import Literal

from .emission_engine import EmissionEngine
from .models import CompanyProfile, EnergyConsumption
from .rules_engine import RulesEngine
from .tep_engine import TepEngine

Framework = Literal["EU_TAXONOMY", "TR_GREEN_TAXONOMY"]
CriterionState = Literal["YES", "NO", "UNKNOWN", "NOT_APPLICABLE"]


@dataclass(frozen=True)
class CarbonLine:
    source: str
    quantity: float
    unit: str
    scope: str
    year: int
    factor: float
    factor_unit: str
    factor_source: str
    factor_status: str
    emissions_tco2e: float


@dataclass(frozen=True)
class CarbonAssessment:
    reporting_year: int
    lines: tuple[CarbonLine, ...]
    total_tco2e: float
    status: str
    warnings: tuple[str, ...]
    calculation_id: str
    generated_at: str

    def to_dict(self) -> dict:
        return {
            "reporting_year": self.reporting_year,
            "lines": [asdict(line) for line in self.lines],
            "total_tco2e": self.total_tco2e,
            "status": self.status,
            "warnings": list(self.warnings),
            "calculation_id": self.calculation_id,
            "generated_at": self.generated_at,
        }


class CarbonAssessmentService:
    """Calculate only emissions for which an exact-year factor is available."""

    def __init__(self, engine: EmissionEngine | None = None) -> None:
        self.engine = engine or EmissionEngine()

    def assess(
        self,
        energy: tuple[EnergyConsumption, ...] | list[EnergyConsumption],
        year: int,
        electricity_connection: str = "distribution",
    ) -> CarbonAssessment:
        if not isinstance(year, int) or year < 1900 or year > 2200:
            raise ValueError("Raporlama yılı geçerli bir tam sayı olmalıdır.")
        lines: list[CarbonLine] = []
        warnings: list[str] = []
        for item in energy:
            source = item.source.lower()
            unit = item.unit.lower()
            if source in {"electricity", "elektrik"} and unit == "kwh":
                factor_key = f"electricity_{electricity_connection.lower()}"
                factor = self.engine._get(factor_key, "kwh", year, "Scope 2")
                emissions = self.engine.calculate_scope_2_electricity(
                    item, year, connection=electricity_connection
                )
                scope = "Scope 2"
            else:
                factor = self.engine._get(source, unit, year, "Scope 1")
                emissions = self.engine.calculate_scope_1(item, year)
                scope = "Scope 1"
            lines.append(CarbonLine(
                source=item.source,
                quantity=item.quantity,
                unit=item.unit,
                scope=scope,
                year=year,
                factor=factor.factor_tco2e_per_unit,
                factor_unit=f"tCO2e/{factor.unit}",
                factor_source=factor.source_url,
                factor_status=factor.status,
                emissions_tco2e=emissions,
            ))
            if item.data_quality in {"estimated", "missing"}:
                warnings.append(
                    f"{item.source} girdisi {item.data_quality} olarak işaretli; sonuç kesin envanter değildir."
                )
            if factor.status != "official_published":
                warnings.append(f"{item.source} emisyon faktörü uzman doğrulaması gerektiriyor.")
        import hashlib
        import json
        payload = {
            "year": year,
            "connection": electricity_connection,
            "lines": [asdict(line) for line in lines],
        }
        calculation_id = "CARBON-" + hashlib.sha256(
            json.dumps(payload, sort_keys=True).encode("utf-8")
        ).hexdigest()[:16]
        return CarbonAssessment(
            reporting_year=year,
            lines=tuple(lines),
            total_tco2e=round(sum(line.emissions_tco2e for line in lines), 6),
            status="PRELIMINARY_ESTIMATE",
            warnings=tuple(warnings),
            calculation_id=calculation_id,
            generated_at=date.today().isoformat(),
        )


@dataclass(frozen=True)
class TaxonomyCriterion:
    criterion_id: str
    label: str
    state: CriterionState
    evidence_ids: tuple[str, ...] = ()
    note: str = ""


@dataclass(frozen=True)
class TaxonomyAssessment:
    framework: Framework
    framework_version: str
    activity_code: str
    activity_description: str
    status: str
    criteria: tuple[TaxonomyCriterion, ...]
    missing_evidence: tuple[str, ...]
    warnings: tuple[str, ...]
    assessment_id: str
    generated_at: str

    def to_dict(self) -> dict:
        return {
            "framework": self.framework,
            "framework_version": self.framework_version,
            "activity_code": self.activity_code,
            "activity_description": self.activity_description,
            "status": self.status,
            "criteria": [asdict(item) for item in self.criteria],
            "missing_evidence": list(self.missing_evidence),
            "warnings": list(self.warnings),
            "assessment_id": self.assessment_id,
            "generated_at": self.generated_at,
        }


class TaxonomyScreeningEngine:
    """Framework-separated checklist engine; never claims formal alignment."""

    CRITERIA = (
        ("ACTIVITY_ELIGIBILITY", "Faaliyetin ilgili çerçevede uygun faaliyet olarak sınıflandırılması"),
        ("SUBSTANTIAL_CONTRIBUTION", "En az bir çevresel hedefe önemli katkı"),
        ("DNSH", "Diğer çevresel hedeflere önemli zarar vermeme (DNSH)"),
        ("MINIMUM_SAFEGUARDS", "Asgari sosyal güvence koşulları"),
        ("TECHNICAL_SCREENING", "Uygulanabilir teknik tarama kriterlerinin karşılanması"),
    )
    FRAMEWORKS = {"EU_TAXONOMY", "TR_GREEN_TAXONOMY"}

    def assess(
        self,
        framework: Framework,
        framework_version: str,
        activity_code: str,
        activity_description: str,
        states: dict[str, CriterionState],
        evidence: dict[str, tuple[str, ...]] | None = None,
        notes: dict[str, str] | None = None,
    ) -> TaxonomyAssessment:
        if framework not in self.FRAMEWORKS:
            raise ValueError("Framework EU_TAXONOMY veya TR_GREEN_TAXONOMY olmalıdır.")
        if not framework_version.strip():
            raise ValueError("Kriter/mevzuat sürümü zorunludur; güncel sürüm varsayılmaz.")
        if not activity_code.strip() or not activity_description.strip():
            raise ValueError("Faaliyet kodu ve açıklaması zorunludur.")
        evidence = evidence or {}
        notes = notes or {}
        criteria: list[TaxonomyCriterion] = []
        missing: list[str] = []
        warnings: list[str] = []
        known_ids = {item[0] for item in self.CRITERIA}
        unknown_ids = set(states) - known_ids
        if unknown_ids:
            raise ValueError(f"Bilinmeyen kriter kimliği: {', '.join(sorted(unknown_ids))}")
        for criterion_id, label in self.CRITERIA:
            state = states.get(criterion_id, "UNKNOWN")
            if state not in {"YES", "NO", "UNKNOWN", "NOT_APPLICABLE"}:
                raise ValueError(f"{criterion_id} için geçersiz durum: {state}")
            evidence_ids = tuple(evidence.get(criterion_id, ()))
            note = notes.get(criterion_id, "")
            if state in {"YES", "NO"} and not evidence_ids:
                missing.append(criterion_id)
            if state == "UNKNOWN":
                missing.append(criterion_id)
            if state == "NOT_APPLICABLE" and not note.strip():
                warnings.append(f"{criterion_id}: uygulanamaz gerekçesi belgelenmeli.")
            criteria.append(TaxonomyCriterion(criterion_id, label, state, evidence_ids, note))

        values = [item.state for item in criteria]
        if "NO" in values:
            status = "SCREENING_NOT_ALIGNED"
        elif "UNKNOWN" in values:
            status = "INSUFFICIENT_DATA"
        elif missing:
            status = "EVIDENCE_INCOMPLETE"
        elif any(item.state == "NOT_APPLICABLE" and not item.note.strip() for item in criteria):
            status = "EXPERT_REVIEW_REQUIRED"
        else:
            status = "POTENTIALLY_ALIGNED_REQUIRES_EXPERT_VERIFICATION"
        warnings.extend([
            "Bu çıktı ön taramadır; resmî taksonomi uyum kararı veya sertifika değildir.",
            "Faaliyet kodu, kriterler, mevzuat sürümü ve kanıtlar yetkin uzman tarafından doğrulanmalıdır.",
        ])
        import hashlib
        import json
        payload = {
            "framework": framework,
            "version": framework_version,
            "activity_code": activity_code,
            "states": states,
            "evidence": evidence,
        }
        assessment_id = "TAX-" + hashlib.sha256(
            json.dumps(payload, sort_keys=True, default=list).encode("utf-8")
        ).hexdigest()[:16]
        return TaxonomyAssessment(
            framework=framework,
            framework_version=framework_version,
            activity_code=activity_code,
            activity_description=activity_description,
            status=status,
            criteria=tuple(criteria),
            missing_evidence=tuple(sorted(set(missing))),
            warnings=tuple(warnings),
            assessment_id=assessment_id,
            generated_at=date.today().isoformat(),
        )


class SustainabilityCoreService:
    """Small orchestration seam for later ANNE AI / VITA Intelligence adapters."""

    def __init__(self) -> None:
        self.carbon = CarbonAssessmentService()
        self.taxonomy = TaxonomyScreeningEngine()
        self.tep = TepEngine()
        self.rules = RulesEngine()

    def assess_ets(self, company: CompanyProfile, reporting_year: int) -> dict:
        total_tep, _ = self.tep.calculate_total(company.energy)
        result = self.rules.assess_tr_ets_readiness(company, total_tep, str(reporting_year))
        return {
            "rule_id": result.rule_id,
            "status": result.status,
            "reason": result.reason,
            "measured_value": result.measured_value,
            "threshold": result.threshold,
            "unit": result.unit,
            "source_url": result.source_url,
            "rule_version": result.rule_version,
            "warnings": list(result.warnings),
            "evidence_required": result.evidence_required,
        }
"
"""Application service for auditable company assessments."""
from __future__ import annotations

import hashlib
import json

from .models import AssessmentReport, CompanyProfile
from .rules_engine import RulesEngine
from .tep_engine import TepEngine


class AssessmentService:
    def __init__(self, tep_engine: TepEngine | None = None, rules_engine: RulesEngine | None = None) -> None:
        self.tep_engine = tep_engine or TepEngine()
        self.rules_engine = rules_engine or RulesEngine()

    def assess(self, company: CompanyProfile, reporting_period: str) -> AssessmentReport:
        if not reporting_period or len(reporting_period) != 4 or not reporting_period.isdigit():
            raise ValueError("Raporlama dönemi YYYY formatında olmalıdır.")
        total_tep, tep_results = self.tep_engine.calculate_total(company.energy)
        rules = self.rules_engine.assess_energy_manager(company, total_tep, reporting_period)
        rules.append(self.rules_engine.assess_tr_ets_readiness(company, total_tep, reporting_period))
        payload = {"company_id": company.company_id, "period": reporting_period, "energy": [item.__dict__ for item in company.energy]}
        run_id = "RUN-" + hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()[:16]
        return AssessmentReport(
            company_id=company.company_id,
            reporting_period=reporting_period,
            total_tep=total_tep,
            tep_results=tep_results,
            rule_results=rules,
            calculation_run_id=run_id,
        )

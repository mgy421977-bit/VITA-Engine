"""Run a transparent TEP and regulatory pre-assessment example.

Usage: PYTHONPATH=. python examples/tep_compliance_example.py
"""
from compliance import AssessmentService, CompanyProfile, EnergyConsumption, RoadmapService


def main() -> None:
    company = CompanyProfile(
        company_id="DEMO-001",
        name="Örnek Endüstriyel Tesis",
        facility_type="industrial",
        energy=(
            EnergyConsumption("electricity", 11_630_000, "kWh", "2025", data_quality="invoiced"),
            EnergyConsumption(
                "natural_gas", 100_000, "Sm3", "2025",
                data_quality="invoiced",
                lower_heating_value_mj_per_unit=34.5,
                note="Tedarikçi faturası alt ısıl değeri; doğrulama gerekir.",
            ),
        ),
        emissions_capacity_tco2e=None,
    )
    report = AssessmentService().assess(company, "2025")
    actions = RoadmapService().generate(report.rule_results)

    print(f"Firma: {company.name}")
    print(f"Toplam TEP: {report.total_tep:.3f}")
    print(f"Hesap izi: {report.calculation_run_id}")
    for rule in report.rule_results:
        print(f"[{rule.status}] {rule.title}: {rule.reason}")
    print("Yol haritası:")
    for action in actions:
        print(f"{action.priority} - {action.title} ({action.target_days} gün)")


if __name__ == "__main__":
    main()

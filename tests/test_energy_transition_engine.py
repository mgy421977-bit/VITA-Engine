from compliance.models import CompanyProfile, EnergyConsumption
from energy_transition import EnergyTransitionEngine


def test_energy_transition_assessment_composes_baseline_compliance_and_roadmap():
    company = CompanyProfile(
        company_id="TEST-001",
        name="Test Factory",
        facility_type="industrial",
        annual_emissions_tco2e=1000,
        emissions_capacity_tco2e=1000,
        energy=(
            EnergyConsumption(
                source="electricity",
                quantity=100000,
                unit="kWh",
                period="2025",
            ),
        ),
    )

    result = EnergyTransitionEngine().assess(company, "2025")

    assert result.baseline.annual_energy_kwh == 100000
    assert result.baseline.total_tep > 0
    assert result.regulatory.ets_status == "NEEDS_EXPERT_REVIEW"
    assert len(result.opportunities) >= 5
    assert len(result.scenarios) == 3
    assert result.feasibility is not None
    assert result.feasibility.financial_status == "BLOCKED"
    assert result.calculation_run_id.startswith("RUN-")


def test_missing_electricity_does_not_create_fake_ges_feasibility():
    company = CompanyProfile(
        company_id="TEST-002",
        name="Test Site",
        facility_type="other",
        energy=(),
    )

    result = EnergyTransitionEngine().assess(company, "2025")

    ges = next(item for item in result.opportunities if item.opportunity_id == "OPP-GES")
    assert ges.status == "BLOCKED"
    assert result.baseline.scope_2_tco2e is None
    assert "annual_electricity_kwh" in result.feasibility.missing_inputs
    assert "validated_scope_2_emission_factor" not in result.feasibility.missing_inputs


def test_measured_zero_electricity_is_not_treated_as_missing():
    company = CompanyProfile(
        company_id="TEST-004",
        name="New Facility",
        facility_type="industrial",
        annual_emissions_tco2e=0,
        energy=(
            EnergyConsumption(
                source="electricity",
                quantity=0,
                unit="kWh",
                period="2025",
            ),
        ),
    )

    result = EnergyTransitionEngine().assess(company, "2025")

    assert result.baseline.annual_energy_kwh == 0
    assert "annual_electricity_kwh" not in result.feasibility.missing_inputs


def test_to_dict_is_serializable_shape():
    company = CompanyProfile(
        company_id="TEST-003",
        name="Test Building",
        facility_type="commercial_building",
        energy=(
            EnergyConsumption(
                source="electricity",
                quantity=50000,
                unit="kWh",
                period="2025",
            ),
        ),
    )

    result = EnergyTransitionEngine().assess(company, "2025")
    payload = result.to_dict()

    assert payload["engine_version"] == "VITA-ETA-1.0"
    assert "baseline" in payload
    assert "regulatory" in payload
    assert "roadmap" in payload

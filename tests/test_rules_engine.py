from compliance.models import CompanyProfile
from compliance.rules_engine import RulesEngine


def test_tr_ets_category_a_is_not_misclassified_as_out_of_scope():
    for capacity in (0, 25_000, 50_000):
        company = CompanyProfile(
            company_id=f"A-{capacity}",
            name="Category A test facility",
            facility_type="industrial",
            emissions_capacity_tco2e=capacity,
        )
        result = RulesEngine().assess_tr_ets_readiness(company, 0, "2026")
        assert result.status == "NEEDS_EXPERT_REVIEW"
        assert "Kategori A" in result.reason
        assert "Ek-1" in result.reason


def test_tr_ets_capacity_bands_remain_pre_assessment_only():
    cases = (
        (50_001, "Kategori B"),
        (500_000, "Kategori B"),
        (500_001, "Kategori C"),
    )
    for capacity, category in cases:
        company = CompanyProfile(
            company_id=f"CAP-{capacity}",
            name="Test facility",
            facility_type="industrial",
            emissions_capacity_tco2e=capacity,
        )
        result = RulesEngine().assess_tr_ets_readiness(company, 0, "2026")
        assert result.status == "NEEDS_EXPERT_REVIEW"
        assert category in result.reason
        assert "Ek-1" in result.reason

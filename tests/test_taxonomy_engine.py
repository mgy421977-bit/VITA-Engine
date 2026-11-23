from compliance.taxonomy_engine import (
    ENVIRONMENTAL_OBJECTIVES,
    TaxonomyActivity,
    TaxonomyEngine,
)


def test_taxonomy_fails_closed_without_activity_criteria():
    engine = TaxonomyEngine()
    result = engine.assess(
        activity_code="UNKNOWN-ENERGY-ACTIVITY",
        contribution_objectives=(ENVIRONMENTAL_OBJECTIVES[0],),
        do_no_significant_harm=True,
        minimum_social_safeguards=True,
    )
    assert result.status == "ELIGIBLE_PENDING_CRITERIA"
    assert not result.is_verified_alignment


def test_taxonomy_requires_all_three_alignment_conditions():
    engine = TaxonomyEngine((
        TaxonomyActivity("TEST-001", "Test activity", "Energy"),
    ))
    result = engine.assess(
        activity_code="TEST-001",
        contribution_objectives=(ENVIRONMENTAL_OBJECTIVES[0],),
        do_no_significant_harm=True,
        minimum_social_safeguards=False,
    )
    assert result.status == "NEEDS_EXPERT_REVIEW"


def test_taxonomy_never_claims_alignment_without_technical_criteria_catalog():
    engine = TaxonomyEngine((
        TaxonomyActivity("TEST-001", "Test activity", "Energy"),
    ))
    result = engine.assess(
        activity_code="TEST-001",
        contribution_objectives=(
            ENVIRONMENTAL_OBJECTIVES[0],
            ENVIRONMENTAL_OBJECTIVES[2],
        ),
        do_no_significant_harm=True,
        minimum_social_safeguards=True,
    )
    assert result.status == "ELIGIBLE_PENDING_CRITERIA"
    assert not result.is_verified_alignment
    assert "teknik tarama kriterleri" in result.reason.lower()

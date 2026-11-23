"""Türkiye Yeşil Taksonomisi 2026 assessment boundary.

This module models the published regulatory framework without inventing the
technical screening criteria in Annex I. Activity-level criteria must be
loaded from a verified regulatory catalog before a conformity conclusion is
made. A registered activity and high-level DNSH/safeguard flags are not enough
to establish alignment.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

TaxonomyStatus = Literal[
    "ALIGNED",
    "NOT_ALIGNED",
    "ELIGIBLE_PENDING_CRITERIA",
    "NOT_IN_SCOPE",
    "UNKNOWN",
    "NEEDS_EXPERT_REVIEW",
]

TAXONOMY_SOURCE = (
    "https://www.resmigazete.gov.tr/eskiler/2026/09/20260924-1.htm"
)
TAXONOMY_VERSION = "TR-GREEN-TAXONOMY-2026-09-24"

ENVIRONMENTAL_OBJECTIVES = (
    "GHG_MITIGATION",
    "CLIMATE_ADAPTATION",
    "WATER_MARINE_RESOURCES",
    "CIRCULAR_ECONOMY",
    "POLLUTION_PREVENTION_CONTROL",
    "BIODIVERSITY_ECOSYSTEMS",
)


@dataclass(frozen=True)
class TaxonomyActivity:
    activity_code: str
    title: str
    sector: str
    source: str = TAXONOMY_SOURCE
    version: str = TAXONOMY_VERSION


@dataclass(frozen=True)
class TaxonomyAssessment:
    status: TaxonomyStatus
    activity_code: str | None
    activity_title: str | None
    sector: str | None
    significant_contribution_objectives: tuple[str, ...]
    do_no_significant_harm_checked: bool
    minimum_social_safeguards_checked: bool
    reason: str
    source_url: str = TAXONOMY_SOURCE
    regulation_version: str = TAXONOMY_VERSION

    @property
    def is_verified_alignment(self) -> bool:
        return self.status == "ALIGNED"


class TaxonomyEngine:
    """Framework-level taxonomy assessment with a fail-closed boundary."""

    def __init__(self, activities: tuple[TaxonomyActivity, ...] = ()) -> None:
        self._activities = {item.activity_code: item for item in activities}

    def register_activity(self, activity: TaxonomyActivity) -> None:
        self._activities[activity.activity_code] = activity

    def assess(
        self,
        *,
        activity_code: str | None,
        contribution_objectives: tuple[str, ...] = (),
        do_no_significant_harm: bool | None = None,
        minimum_social_safeguards: bool | None = None,
    ) -> TaxonomyAssessment:
        if not activity_code:
            return TaxonomyAssessment(
                status="UNKNOWN",
                activity_code=None,
                activity_title=None,
                sector=None,
                significant_contribution_objectives=(),
                do_no_significant_harm_checked=False,
                minimum_social_safeguards_checked=False,
                reason="Türkiye Yeşil Taksonomisi faaliyet kodu girilmedi.",
            )

        activity = self._activities.get(activity_code)
        objectives = tuple(
            item for item in contribution_objectives
            if item in ENVIRONMENTAL_OBJECTIVES
        )

        if activity is None:
            return TaxonomyAssessment(
                status="ELIGIBLE_PENDING_CRITERIA",
                activity_code=activity_code,
                activity_title=None,
                sector=None,
                significant_contribution_objectives=objectives,
                do_no_significant_harm_checked=bool(do_no_significant_harm),
                minimum_social_safeguards_checked=bool(minimum_social_safeguards),
                reason=(
                    "Faaliyet kodu yerel teknik kriter kataloğunda bulunmuyor. "
                    "Ek-1 ve teknik tarama kriterleri doğrulanmadan uyum kararı verilemez."
                ),
            )

        if not objectives or do_no_significant_harm is not True or minimum_social_safeguards is not True:
            return TaxonomyAssessment(
                status="NEEDS_EXPERT_REVIEW",
                activity_code=activity.activity_code,
                activity_title=activity.title,
                sector=activity.sector,
                significant_contribution_objectives=objectives,
                do_no_significant_harm_checked=do_no_significant_harm is True,
                minimum_social_safeguards_checked=minimum_social_safeguards is True,
                reason=(
                    "Önemli ölçüde katkı, önemli zarar vermeme ve asgari sosyal "
                    "koruma koşullarının tamamı doğrulanmadan taksonomi uyumu kurulamaz."
                ),
            )

        # TaxonomyActivity currently contains identity metadata only. The
        # activity-specific technical screening criteria catalog and evidence
        # evaluation are not implemented, so an ALIGNED conclusion is unsafe.
        return TaxonomyAssessment(
            status="ELIGIBLE_PENDING_CRITERIA",
            activity_code=activity.activity_code,
            activity_title=activity.title,
            sector=activity.sector,
            significant_contribution_objectives=objectives,
            do_no_significant_harm_checked=True,
            minimum_social_safeguards_checked=True,
            reason=(
                "Genel katkı, DNSH ve asgari sosyal güvence girdileri sağlandı; "
                "ancak faaliyete özgü teknik tarama kriterleri ve kanıtlar "
                "doğrulanmış bir katalog üzerinden değerlendirilmedi. "
                "Bu nedenle ALIGNED sonucu üretilemez."
            ),
        )


__all__ = [
    "ENVIRONMENTAL_OBJECTIVES",
    "TAXONOMY_SOURCE",
    "TAXONOMY_VERSION",
    "TaxonomyActivity",
    "TaxonomyAssessment",
    "TaxonomyEngine",
]

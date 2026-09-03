"""Deterministic roadmap generation from compliance results."""
from __future__ import annotations

from .models import RoadmapAction, RuleResult


class RoadmapService:
    def generate(self, rules: list[RuleResult]) -> list[RoadmapAction]:
        actions: list[RoadmapAction] = []
        for rule in rules:
            if rule.status == "NON_COMPLIANT":
                actions.append(RoadmapAction(
                    action_id=f"ACT-{rule.rule_id}",
                    title=f"{rule.title} için uyum aksiyon planı oluştur",
                    priority="P0",
                    reason=rule.reason,
                    owner="Enerji yöneticisi / çevre sorumlusu",
                    target_days=30,
                    expected_impact="Yasal riskin ve eksik yükümlülüklerin azaltılması",
                ))
            elif rule.status == "UNKNOWN":
                actions.append(RoadmapAction(
                    action_id=f"DATA-{rule.rule_id}",
                    title=f"{rule.title} için eksik veri ve kanıtları tamamla",
                    priority="P0",
                    reason=rule.reason,
                    owner="Firma veri sorumlusu",
                    target_days=14,
                    expected_impact="Değerlendirme belirsizliğinin azaltılması",
                ))
            elif rule.status == "NEEDS_EXPERT_REVIEW":
                actions.append(RoadmapAction(
                    action_id=f"REVIEW-{rule.rule_id}",
                    title=f"{rule.title} için uzman mevzuat incelemesi al",
                    priority="P0",
                    reason=rule.reason,
                    owner="Yetkin enerji/çevre uzmanı",
                    target_days=21,
                    expected_impact="Yanlış kapsam veya izin kararının önlenmesi",
                ))
        if not actions:
            actions.append(RoadmapAction(
                action_id="P1-ENERGY-AUDIT",
                title="Enerji verimliliği fırsatlarını ve azaltım projelerini değerlendir",
                priority="P1",
                reason="Otomatik kural taramasında açık uyum aksiyonu tespit edilmedi.",
                owner="Enerji yöneticisi",
                target_days=60,
                expected_impact="TEP ve CO₂e azaltım potansiyelinin belirlenmesi",
            ))
        return actions

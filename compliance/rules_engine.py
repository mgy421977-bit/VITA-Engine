"""Versioned, explainable Turkish energy/emissions compliance rules."""
from __future__ import annotations

from .models import CompanyProfile, RuleResult

ETKB_SOURCE = "https://enerji.gov.tr/bilgi-merkezi-enerji-verimliligi-olcme-degerlendirme"
TR_ETS_SOURCE = "https://iklim.gov.tr/turkiye-emisyon-ticaret-sistemi-yonetmeligi-yayimlandi-haber-4996"
RULE_VERSION = "TR-ETS-2026-08-27"


class RulesEngine:
    def assess_energy_manager(self, company: CompanyProfile, total_tep: float, reporting_period: str) -> list[RuleResult]:
        results: list[RuleResult] = []
        common = {
            "source_url": ETKB_SOURCE,
            "rule_version": RULE_VERSION,
            "evidence_required": True,
        }
        if company.facility_type == "industrial":
            results.append(RuleResult(
                rule_id="ETKB-ENERGY-MANAGER-IND-1000",
                title="Endüstriyel işletme enerji yöneticisi eşiği",
                status="NEEDS_EXPERT_REVIEW" if total_tep >= 1000 else "NOT_IN_SCOPE",
                reason=(
                    f"Raporlama dönemi toplamı {total_tep:.3f} TEP; eşik 1.000 TEP'tir. "
                    "Eşik karşılandığında enerji yöneticisi yükümlülüğü ve görevlendirme kanıtı "
                    "uzman tarafından doğrulanmalıdır; tek başına tüketim verisi ihlal kanıtı değildir."
                ),
                measured_value=total_tep, threshold=1000, unit="TEP/yıl",
                article_reference="5627 sayılı Kanun kapsamındaki ETKB ölçme/değerlendirme eşiği",
                **common,
            ))
        elif company.facility_type == "public_building":
            status, reason = _or_threshold_status(total_tep, company.annual_floor_area_m2, 250, 10000, "TEP/yıl", "m²")
            results.append(RuleResult(
                rule_id="ETKB-ENERGY-MANAGER-PUBLIC",
                title="Kamu binası enerji yöneticisi eşiği",
                status=status, reason=reason, measured_value=total_tep, threshold=250, unit="TEP/yıl veya m²",
                article_reference="5627 sayılı Kanun kapsamındaki ETKB ölçme/değerlendirme eşiği", **common,
            ))
        elif company.facility_type == "commercial_building":
            status, reason = _or_threshold_status(total_tep, company.annual_floor_area_m2, 500, 20000, "TEP/yıl", "m²")
            results.append(RuleResult(
                rule_id="ETKB-ENERGY-MANAGER-COMMERCIAL",
                title="Ticari/hizmet binası enerji yöneticisi eşiği",
                status=status, reason=reason, measured_value=total_tep, threshold=500, unit="TEP/yıl veya m²",
                article_reference="5627 sayılı Kanun kapsamındaki ETKB ölçme/değerlendirme eşiği", **common,
            ))
        elif company.facility_type == "power_plant":
            value = company.installed_power_mw
            status = "UNKNOWN" if value is None else ("NEEDS_EXPERT_REVIEW" if value >= 100 else "NOT_IN_SCOPE")
            results.append(RuleResult(
                rule_id="ETKB-ENERGY-MANAGER-POWER-100MW",
                title="Elektrik üretim tesisi kurulu güç eşiği",
                status=status,
                reason=(
                    "Kurulu güç verisi eksik."
                    if value is None
                    else f"Kurulu güç {value:.3f} MW; eşik 100 MW'tır. Eşik karşılandıysa enerji yöneticisi yükümlülüğü ve görevlendirme kanıtı doğrulanmalıdır."
                ),
                measured_value=value, threshold=100, unit="MW", article_reference="ETKB ölçme/değerlendirme eşiği", **common,
            ))
        elif company.facility_type == "osb":
            value = company.active_business_count
            status = "UNKNOWN" if value is None else ("NEEDS_EXPERT_REVIEW" if value >= 50 else "NOT_IN_SCOPE")
            results.append(RuleResult(
                rule_id="ETKB-ENERGY-MANAGER-OSB-50",
                title="OSB faal işletme sayısı eşiği",
                status=status,
                reason=(
                    "Faal işletme sayısı verisi eksik."
                    if value is None
                    else f"Faal işletme sayısı {value}; eşik 50'dir. Eşik karşılandıysa enerji yöneticisi yükümlülüğü ve görevlendirme kanıtı doğrulanmalıdır."
                ),
                measured_value=value, threshold=50, unit="işletme", article_reference="ETKB ölçme/değerlendirme eşiği", **common,
            ))
        else:
            results.append(RuleResult(
                rule_id="ETKB-ENERGY-MANAGER-CLASSIFICATION",
                title="Tesis türü sınıflandırması",
                status="NEEDS_EXPERT_REVIEW",
                reason="Tesis türü için otomatik eşik tanımlı değil; uzman sınıflandırması gerekir.",
                measured_value=total_tep, threshold=None, unit="TEP/yıl", article_reference="ETKB kapsam doğrulaması", **common,
            ))
        return results

    def assess_tr_ets_readiness(self, company: CompanyProfile, total_tep: float, reporting_period: str) -> RuleResult:
        value = company.emissions_capacity_tco2e
        if value is None:
            return RuleResult(
                rule_id="TR-ETS-SCOPE-REVIEW",
                title="TR ETS kapsamı ve emisyon izni ön değerlendirmesi",
                status="UNKNOWN",
                reason="Tesisin emisyon kapasitesi girilmediği için kapsam kararı verilemez.",
                measured_value=None, threshold=50000, unit="tCO₂e/yıl kapasite",
                source_url=TR_ETS_SOURCE,
                article_reference="Türkiye Emisyon Ticaret Sistemi Yönetmeliği Madde 5-7 ve Ek-1",
                rule_version=RULE_VERSION,
                warnings=("Faaliyet Ek-1 eşleştirmesi ve geçiş hükümleri ayrıca doğrulanmalıdır.",),
            )

        if value <= 50000:
            status = "NEEDS_EXPERT_REVIEW"
            reason = (
                f"Beyan edilen ihtiyatlı yıllık kapasite {value:.3f} tCO₂e; "
                "bu değer Kategori A kapasite bandındadır (50.000 tCO₂e veya altı). "
                "Kategori A, tek başına kapsam dışılık anlamına gelmez. "
                "Tesisin Yönetmelik Ek-1 faaliyet eşleştirmesi ve diğer kapsam koşulları doğrulanmalıdır."
            )
        elif value <= 500000:
            status = "NEEDS_EXPERT_REVIEW"
            reason = (
                f"Beyan edilen ihtiyatlı yıllık kapasite {value:.3f} tCO₂e; "
                "50.000 tCO₂e üzeri ve 500.000 tCO₂e altında/eşit, yani Kategori B ön taraması. "
                "Faaliyet Ek-1 eşleştirmesi ve izin koşulları doğrulanmalıdır."
            )
        else:
            status = "NEEDS_EXPERT_REVIEW"
            reason = (
                f"Beyan edilen ihtiyatlı yıllık kapasite {value:.3f} tCO₂e; "
                "500.000 tCO₂e üzeri, yani Kategori C ön taraması. "
                "Faaliyet Ek-1 eşleştirmesi ve izin koşulları doğrulanmalıdır."
            )

        return RuleResult(
            rule_id="TR-ETS-SCOPE-REVIEW",
            title="TR ETS kapsamı ve emisyon izni ön değerlendirmesi",
            status=status,
            reason=reason,
            measured_value=value,
            threshold=50000,
            unit="tCO₂e/yıl kapasite",
            source_url=TR_ETS_SOURCE,
            article_reference="Türkiye Emisyon Ticaret Sistemi Yönetmeliği Madde 5-7 ve Ek-1",
            rule_version=RULE_VERSION,
            warnings=("Bu sonuç resmi emisyon izni veya ETS kapsam kararı değildir.",),
        )


def _or_threshold_status(total_tep: float, area: float | None, tep_threshold: float, area_threshold: float, tep_unit: str, area_unit: str) -> tuple[str, str]:
    if area is None:
        if total_tep >= tep_threshold:
            return "NEEDS_EXPERT_REVIEW", f"Tüketim {total_tep:.3f} TEP; {tep_threshold} TEP eşiği karşılanmıştır. Enerji yöneticisi yükümlülüğü ve görevlendirme kanıtı doğrulanmalıdır."
        return "UNKNOWN", f"Tüketim {total_tep:.3f} TEP; alan verisi eksik olduğu için OR koşulu tamamlanamıyor."
    if total_tep >= tep_threshold or area >= area_threshold:
        return "NEEDS_EXPERT_REVIEW", f"Tüketim {total_tep:.3f} TEP ve alan {area:.2f} m²; eşiklerden en az biri karşılanmıştır. Enerji yöneticisi yükümlülüğü ve görevlendirme kanıtı doğrulanmalıdır."
    return "NOT_IN_SCOPE", f"Tüketim {total_tep:.3f} TEP ve alan {area:.2f} m²; iki eşik de aşılmamıştır."

"""Validated in-process tool adapter for ANNE AI / VITA Intelligence.

This adapter is callable Python code, not a network API or proof of a live ANNE
runtime connection. Keep all calculations in deterministic VITA domain services.
"""
from __future__ import annotations

from typing import Any
from compliance.models import CompanyProfile, EnergyConsumption
from compliance.sustainability_core import (
    CarbonAssessmentService,
    SustainabilityCoreService,
    TaxonomyScreeningEngine,
)

_ALLOWED_OPERATIONS = {"carbon_assess", "tr_ets_precheck", "taxonomy_screen"}


def _required_text(payload: dict[str, Any], key: str) -> str:
    value = payload.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{key} alanı zorunludur.")
    return value.strip()


def _energy_items(raw: Any) -> tuple[EnergyConsumption, ...]:
    if not isinstance(raw, list) or not raw:
        raise ValueError("energy en az bir enerji girdisi içeren liste olmalıdır.")
    items = []
    for index, row in enumerate(raw):
        if not isinstance(row, dict):
            raise ValueError(f"energy[{index}] nesne olmalıdır.")
        quantity = row.get("quantity")
        if isinstance(quantity, bool) or not isinstance(quantity, (int, float)):
            raise ValueError(f"energy[{index}].quantity sayısal olmalıdır.")
        evidence_ids = row.get("evidence_ids", [])
        if not isinstance(evidence_ids, list) or any(not isinstance(item, str) for item in evidence_ids):
            raise ValueError(f"energy[{index}].evidence_ids metin listesi olmalıdır.")
        data_quality = row.get("data_quality", "invoiced")
        if data_quality not in {"measured", "invoiced", "estimated", "missing"}:
            raise ValueError(f"energy[{index}].data_quality geçersiz.")
        items.append(EnergyConsumption(
            source=_required_text(row, "source"),
            quantity=quantity,
            unit=_required_text(row, "unit"),
            period=_required_text(row, "period"),
            facility_id=str(row.get("facility_id", "")),
            evidence_ids=tuple(evidence_ids),
            data_quality=data_quality,
            lower_heating_value_mj_per_unit=row.get("lower_heating_value_mj_per_unit"),
            note=str(row.get("note", "")),
        ))
    return tuple(items)


def handle_anne_request(request: dict[str, Any]) -> dict[str, Any]:
    """Execute one allow-listed VITA operation using validated JSON-like inputs."""
    if not isinstance(request, dict):
        raise ValueError("request bir nesne olmalıdır.")
    request_id = _required_text(request, "request_id")
    operation = _required_text(request, "operation")
    if operation not in _ALLOWED_OPERATIONS:
        raise ValueError(f"Desteklenmeyen operation: {operation}")

    payload = request.get("input")
    if not isinstance(payload, dict):
        raise ValueError("input alanı nesne olmalıdır.")

    if operation == "carbon_assess":
        year = payload.get("reporting_year")
        if isinstance(year, bool) or not isinstance(year, int):
            raise ValueError("reporting_year tam sayı olmalıdır.")
        connection = payload.get("electricity_connection", "distribution")
        if connection not in {"distribution", "transmission"}:
            raise ValueError("electricity_connection distribution veya transmission olmalıdır.")
        result = CarbonAssessmentService().assess(
            _energy_items(payload.get("energy")),
            year,
            electricity_connection=connection,
        ).to_dict()
        status = result["status"]
        warnings = result["warnings"]
        assessment_id = result["calculation_id"]
    elif operation == "taxonomy_screen":
        states = payload.get("states", {})
        evidence = payload.get("evidence", {})
        notes = payload.get("notes", {})
        if not isinstance(states, dict) or not isinstance(evidence, dict) or not isinstance(notes, dict):
            raise ValueError("states, evidence ve notes nesne olmalıdır.")
        for criterion_id, references in evidence.items():
            if not isinstance(references, list) or any(not isinstance(item, str) for item in references):
                raise ValueError(f"evidence.{criterion_id} metin listesi olmalıdır.")
        result_obj = TaxonomyScreeningEngine().assess(
            framework=_required_text(payload, "framework"),
            framework_version=_required_text(payload, "framework_version"),
            activity_code=_required_text(payload, "activity_code"),
            activity_description=_required_text(payload, "activity_description"),
            states=states,
            evidence={k: tuple(v) for k, v in evidence.items()},
            notes=notes,
        )
        result = result_obj.to_dict()
        status = result["status"]
        warnings = result["warnings"]
        assessment_id = result["assessment_id"]
    else:
        year = payload.get("reporting_year")
        if isinstance(year, bool) or not isinstance(year, int):
            raise ValueError("reporting_year tam sayı olmalıdır.")
        energy = _energy_items(payload.get("energy"))
        facility_type = payload.get("facility_type", "other")
        if facility_type not in {"industrial", "public_building", "commercial_building", "power_plant", "osb", "other"}:
            raise ValueError("facility_type desteklenen bir tesis türü olmalıdır.")
        company = CompanyProfile(
            company_id=_required_text(payload, "company_id"),
            name=_required_text(payload, "company_name"),
            facility_type=facility_type,
            annual_floor_area_m2=payload.get("annual_floor_area_m2"),
            installed_power_mw=payload.get("installed_power_mw"),
            active_business_count=payload.get("active_business_count"),
            annual_emissions_tco2e=payload.get("annual_emissions_tco2e"),
            emissions_capacity_tco2e=payload.get("emissions_capacity_tco2e"),
            energy=energy,
        )
        result = SustainabilityCoreService().assess_ets(company, year)
        status = result["status"]
        warnings = result["warnings"]
        assessment_id = f"ETS-{request_id}"

    return {
        "request_id": request_id,
        "operation": operation,
        "status": status,
        "result": result,
        "assessment_id": assessment_id,
        "warnings": list(warnings),
        "human_review_required": True,
        "adapter_version": "1.0.0",
        "execution_mode": "in_process",
    }

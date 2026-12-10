"""Export a VITA rooftop-PV result using ANNE's intake contract schema."""
from __future__ import annotations

import hashlib
import json
import os
from collections.abc import Mapping
from typing import Any

CONTRACT_SCHEMA_VERSION = "1.0"


def _canonical(value: Any) -> str:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    )


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def build_anne_payload(
    *,
    invoice: Mapping[str, Any],
    solar_result: Mapping[str, Any],
    input_snapshot: Mapping[str, Any],
    engine_version: str | None = None,
    git_commit: str | None = None,
    catalog_version: str | None = None,
) -> dict[str, Any]:
    """Create the exact VITA→ANNE v1.0 envelope; never alter SolarEngine output."""
    if not isinstance(invoice, Mapping) or not isinstance(solar_result, Mapping):
        raise TypeError("invoice and solar_result must be mappings")
    if not solar_result:
        raise ValueError("A non-empty SolarEngine result is required")
    if not isinstance(input_snapshot, Mapping) or not input_snapshot:
        raise ValueError("A non-empty calculation input snapshot is required")

    inputs = json.loads(_canonical(dict(input_snapshot)))
    result = json.loads(_canonical(dict(solar_result)))
    invoice_copy = json.loads(_canonical(dict(invoice)))

    warnings = list(invoice_copy.get("warnings") or [])
    warnings.extend(result.get("warnings") or [])
    assumptions = [
        {
            "field": "specific_yield_kwh_per_kwp_year",
            "value": inputs.get("specific_yield_kwh_per_kwp_year"),
            "source": "USER_INPUT_OR_DEFAULT",
        },
        {
            "field": "panel_area_m2",
            "value": inputs.get("panel_area_m2", 2.6),
            "source": "VITA_ENGINE_DEFAULT",
        },
    ]
    provenance = [{
        "source": invoice_copy.get("source", "UNKNOWN"),
        "document_type": invoice_copy.get("document_type", "UNKNOWN"),
        "period_start": invoice_copy.get("period_start"),
        "period_end": invoice_copy.get("period_end"),
        "period_days": invoice_copy.get("period_days"),
        "consumption_kwh": invoice_copy.get("consumption_kwh"),
        "status": invoice_copy.get("status", "UNKNOWN"),
    }]

    input_hash = _digest(inputs)
    result_hash = _digest(result)
    calculation_id = hashlib.sha256(
        f"{input_hash}:{result_hash}".encode("ascii")
    ).hexdigest()

    return {
        "contract_schema_version": CONTRACT_SCHEMA_VERSION,
        "source": {
            "system": "VITA_ENGINE",
            "module": "energy.solar.SolarEngine.calculate_ges",
            "engine_version": engine_version or os.getenv("VITA_ENGINE_VERSION"),
            "git_commit": git_commit or os.getenv("VITA_GIT_COMMIT"),
            "catalog_version": catalog_version or os.getenv("VITA_CATALOG_VERSION"),
        },
        "calculation": {
            "calculation_id": calculation_id,
            "input_snapshot": inputs,
            "input_hash": input_hash,
            "result": result,
            "result_hash": result_hash,
        },
        "context": {
            "assumptions": assumptions,
            "warnings": warnings,
            "provenance": provenance,
        },
        "evaluation": {
            "ruleset_version": "1.0",
            "status": "PENDING",
            "findings": [],
        },
    }


__all__ = ["CONTRACT_SCHEMA_VERSION", "build_anne_payload"]

"""Build the deterministic VITA -> ANNE contract without changing engine outputs.

The adapter copies the raw VITA result mapping and records all calculation inputs
in a separate snapshot. Runtime timestamps are deliberately not accepted here:
they belong beside the contract, not inside the hashed payload.
"""
from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from typing import Any

CONTRACT_SCHEMA_VERSION = "1.0"
RULESET_VERSION = "1.0"
SOURCE_SYSTEM = "VITA_ENGINE"
DEFAULT_MODULE = "energy.solar.SolarEngine.calculate_ges"

# These are aliases only; raw VITA result fields remain unchanged in calculation.result.
RESULT_FIELD_MAPPING = {
    "capacity_kw": "pv_capacity_kwp",
    "annual_kwh": "annual_production_kwh",
    "specific_yield_kwh_per_kwp_year": "specific_yield_kwh_per_kwp_year",
    "requires_engineering_review": "requires_engineering_review",
}


class ContractError(ValueError):
    """Raised when a payload cannot be represented as finite canonical JSON."""


def canonical_json(value: Any) -> str:
    """Return ANNE-compatible stable JSON text for hashing."""
    try:
        return json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
    except (TypeError, ValueError) as exc:
        raise ContractError(f"Value cannot be canonical JSON: {exc}") from exc


def sha256_json(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def _json_copy(value: Any) -> Any:
    """Validate all nested values and return a detached JSON-compatible copy."""
    try:
        return json.loads(canonical_json(value))
    except ContractError:
        raise


def _missing_metadata_findings(source: Mapping[str, Any]) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    for field, code in (
        ("engine_version", "ENGINE_VERSION_MISSING"),
        ("git_commit", "ENGINE_COMMIT_MISSING"),
        ("catalog_version", "CATALOG_VERSION_MISSING"),
    ):
        if not source.get(field):
            findings.append(
                {
                    "code": code,
                    "severity": "WARNING",
                    "message": f"VITA source metadata '{field}' is missing.",
                }
            )
    return findings


def _evaluation(
    *, source: Mapping[str, Any], result: Mapping[str, Any], assumptions: list[Any], warnings: list[Any], provenance: list[Any]
) -> dict[str, Any]:
    findings = _missing_metadata_findings(source)
    if warnings:
        findings.append({"code": "VITA_WARNINGS_PRESENT", "severity": "WARNING", "message": "Original VITA warnings are preserved and require review."})
    if not assumptions:
        findings.append({"code": "ASSUMPTIONS_NOT_RECORDED", "severity": "WARNING", "message": "No explicit assumptions were recorded."})
    if not provenance:
        findings.append({"code": "PROVENANCE_MISSING", "severity": "WARNING", "message": "No provenance references were recorded."})

    status = str(result.get("status", "")).upper()
    if status == "PRELIMINARY_ESTIMATE":
        findings.append({"code": "PRELIMINARY_RESULT", "severity": "WARNING", "message": "VITA marks this result as preliminary; engineering review is required."})
    elif not status:
        findings.append({"code": "RESULT_STATUS_MISSING", "severity": "WARNING", "message": "Original VITA result has no explicit status."})
    if result.get("requires_engineering_review") is True:
        findings.append({"code": "ENGINEERING_REVIEW_REQUIRED", "severity": "WARNING", "message": "VITA explicitly requires engineering review."})

    return {
        "ruleset_version": RULESET_VERSION,
        "status": "REVIEW" if findings else "PASS",
        "findings": findings,
    }


def build_vita_contract(
    *,
    input_snapshot: Mapping[str, Any],
    result: Mapping[str, Any],
    engine_version: str | None = None,
    git_commit: str | None = None,
    catalog_version: str | None = None,
    module: str = DEFAULT_MODULE,
    assumptions: Sequence[Any] = (),
    warnings: Sequence[Any] | None = None,
    provenance: Sequence[Any] = (),
) -> dict[str, Any]:
    """Wrap an existing VITA result without recalculating or altering engine behavior.

    ``input_snapshot`` must contain every argument passed to SolarEngine. ``result``
    is copied field-for-field; RESULT_FIELD_MAPPING documents optional aliases for
    consumers without changing the raw VITA keys. Timestamps are intentionally not
    accepted and therefore cannot affect the canonical hashes.
    """
    if not isinstance(input_snapshot, Mapping) or not input_snapshot:
        raise ContractError("input_snapshot must be a non-empty mapping")
    if not isinstance(result, Mapping) or not result:
        raise ContractError("result must be a non-empty mapping")
    if not isinstance(module, str) or not module.strip():
        raise ContractError("module must be a non-empty string")

    inputs = _json_copy(dict(input_snapshot))
    raw_result = _json_copy(dict(result))
    assumption_list = _json_copy(list(assumptions))
    warning_list = _json_copy(list(warnings if warnings is not None else raw_result.get("warnings", [])))
    provenance_list = _json_copy(list(provenance))

    source = {
        "system": SOURCE_SYSTEM,
        "module": module,
        "engine_version": engine_version,
        "git_commit": git_commit,
        "catalog_version": catalog_version,
    }
    input_hash = sha256_json(inputs)
    result_hash = sha256_json(raw_result)
    calculation_id = hashlib.sha256(f"{input_hash}:{result_hash}".encode("ascii")).hexdigest()
    evaluation = _evaluation(
        source=source,
        result=raw_result,
        assumptions=assumption_list,
        warnings=warning_list,
        provenance=provenance_list,
    )

    return {
        "contract_schema_version": CONTRACT_SCHEMA_VERSION,
        "source": source,
        "calculation": {
            "calculation_id": calculation_id,
            "input_snapshot": inputs,
            "input_hash": input_hash,
            "result": raw_result,
            "result_hash": result_hash,
        },
        "context": {
            "assumptions": assumption_list,
            "warnings": warning_list,
            "provenance": provenance_list,
        },
        "evaluation": evaluation,
    }


def evaluate_vita_contract(payload: Mapping[str, Any]) -> dict[str, Any]:
    """Recheck hashes and preserve ANNE's conservative authority boundary."""
    findings: list[dict[str, str]] = []
    try:
        contract = _json_copy(dict(payload))
        calculation = contract["calculation"]
        if calculation["input_hash"] != sha256_json(calculation["input_snapshot"]):
            findings.append({"code": "INPUT_HASH_MISMATCH", "severity": "ERROR", "message": "Input hash does not match snapshot."})
        if calculation["result_hash"] != sha256_json(calculation["result"]):
            findings.append({"code": "RESULT_HASH_MISMATCH", "severity": "ERROR", "message": "Result hash does not match result."})
        expected_id = hashlib.sha256(f"{calculation['input_hash']}:{calculation['result_hash']}".encode("ascii")).hexdigest()
        if calculation["calculation_id"] != expected_id:
            findings.append({"code": "CALCULATION_ID_MISMATCH", "severity": "ERROR", "message": "Calculation ID does not match hashes."})
    except (KeyError, TypeError, ContractError) as exc:
        findings.append({"code": "INVALID_CONTRACT", "severity": "ERROR", "message": str(exc)})

    status = "FAIL" if any(item["severity"] == "ERROR" for item in findings) else str(payload.get("evaluation", {}).get("status", "REVIEW"))
    return {
        "status": status,
        "ruleset_version": RULESET_VERSION,
        "findings": findings,
        "engineering_approval": False,
        "authorization": "NOT_GRANTED",
    }


__all__ = [
    "CONTRACT_SCHEMA_VERSION",
    "DEFAULT_MODULE",
    "RESULT_FIELD_MAPPING",
    "ContractError",
    "build_vita_contract",
    "canonical_json",
    "evaluate_vita_contract",
    "sha256_json",
]

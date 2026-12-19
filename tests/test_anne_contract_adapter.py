from __future__ import annotations

import hashlib
import json

import pytest

from core.anne_contract_adapter import (
    ContractError,
    build_vita_contract,
    evaluate_vita_contract,
    sha256_json,
)


INPUTS = {
    "location": "İzmir",
    "roof_area_m2": 200.0,
    "daily_consumption_kwh": 150.0,
    "panel_code": "PAN-CW-M12-132TNBR-TOPCON",
    "inverter_code": "INV-HUA-100-M2",
    "specific_yield_kwh_per_kwp_year": 1450.0,
    "panel_area_m2": 2.6,
    "capex_try_per_kw": None,
    "electricity_price_try_per_kwh": None,
    "self_consumption_kwh": None,
    "co2_factor_kg_per_kwh": None,
}
RESULT = {
    "status": "PRELIMINARY_ESTIMATE",
    "capacity_kw": 99.0,
    "annual_kwh": 143550.0,
    "requires_engineering_review": True,
    "warnings": ["screening only"],
}


def make_contract(**overrides):
    values = {
        "input_snapshot": INPUTS,
        "result": RESULT,
        "engine_version": "0.1.0",
        "git_commit": "476fbb5eee71ace5eff4dfc992ea9f0a8fa0105c",
        "catalog_version": "catalog-2026-01",
        "assumptions": ["specific yield is an input assumption"],
        "provenance": ["user-input", "catalog:catalog-2026-01"],
    }
    values.update(overrides)
    return build_vita_contract(**values)


def test_hashes_match_anne_canonical_json_rules() -> None:
    payload = make_contract()
    calculation = payload["calculation"]
    assert calculation["input_hash"] == sha256_json(INPUTS)
    assert calculation["result_hash"] == sha256_json(RESULT)
    assert calculation["calculation_id"] == hashlib.sha256(
        f'{calculation["input_hash"]}:{calculation["result_hash"]}'.encode("ascii")
    ).hexdigest()
    assert json.loads(json.dumps(payload, ensure_ascii=False, sort_keys=True, allow_nan=False)) == payload


def test_non_finite_values_are_rejected() -> None:
    with pytest.raises(ContractError):
        make_contract(input_snapshot={"roof_area_m2": float("nan")})
    with pytest.raises(ContractError):
        make_contract(result={"status": "CALCULATED", "annual_kwh": float("inf")})


def test_missing_metadata_and_preliminary_result_require_review() -> None:
    payload = make_contract(engine_version=None, git_commit=None, catalog_version=None)
    evaluation = payload["evaluation"]
    assert evaluation["status"] == "REVIEW"
    assert "ENGINE_COMMIT_MISSING" in {item["code"] for item in evaluation["findings"]}
    assert "PRELIMINARY_RESULT" in {item["code"] for item in evaluation["findings"]}

    report = evaluate_vita_contract(payload)
    assert report["status"] == "REVIEW"
    assert report["engineering_approval"] is False
    assert report["authorization"] == "NOT_GRANTED"


def test_runtime_timestamps_are_outside_hashed_payload() -> None:
    first = make_contract()
    second = make_contract()
    first_runtime = {**first, "runtime_timestamp": "2026-12-19T01:00:00Z"}
    second_runtime = {**second, "runtime_timestamp": "2026-12-19T02:00:00Z"}
    assert first["calculation"] == second["calculation"]
    assert first_runtime["calculation"] == second_runtime["calculation"]
    assert "runtime_timestamp" not in first
    assert "runtime_timestamp" not in second

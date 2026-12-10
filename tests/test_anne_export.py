from __future__ import annotations

import hashlib
import json

from anne_export import build_anne_payload


def test_vita_payload_matches_anne_contract_and_preserves_original_result() -> None:
    solar = {
        "status": "PRELIMINARY_ESTIMATE",
        "capacity_kw": 12.0,
        "annual_kwh": 17400,
        "warnings": ["Preliminary screening only."],
        "requires_engineering_review": True,
    }
    payload = build_anne_payload(
        invoice={
            "source": "UBL",
            "document_type": "UBL_INVOICE",
            "period_start": "2026-01-01",
            "period_end": "2026-01-30",
            "period_days": 30,
            "consumption_kwh": 1200.0,
            "status": "EXTRACTED",
            "warnings": [],
        },
        solar_result=solar,
        input_snapshot={
            "roof_area_m2": 120.0,
            "daily_consumption_kwh": 40.0,
            "specific_yield_kwh_per_kwp_year": 1450.0,
        },
        engine_version="test-version",
        git_commit="abc123",
        catalog_version="test-catalog",
    )

    assert payload["contract_schema_version"] == "1.0"
    assert payload["source"]["system"] == "VITA_ENGINE"
    assert payload["calculation"]["result"] == solar
    assert payload["calculation"]["input_hash"] == hashlib.sha256(
        json.dumps(
            payload["calculation"]["input_snapshot"],
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
    ).hexdigest()
    assert payload["calculation"]["result"]["status"] == "PRELIMINARY_ESTIMATE"
    assert payload["context"]["provenance"][0]["source"] == "UBL"


def test_export_rejects_missing_solar_result() -> None:
    try:
        build_anne_payload(
            invoice={"source": "MANUAL"},
            solar_result={},
            input_snapshot={"roof_area_m2": 120},
        )
    except ValueError as exc:
        assert "SolarEngine result" in str(exc)
    else:
        raise AssertionError("empty SolarEngine result must be rejected")

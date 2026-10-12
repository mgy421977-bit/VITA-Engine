import pytest

from api.anne_adapter import handle_anne_request


def test_carbon_request_returns_traceable_result_and_review_gate():
    result = handle_anne_request({
        "request_id": "anne-test-001",
        "operation": "carbon_assess",
        "input": {
            "reporting_year": 2025,
            "energy": [{
                "source": "electricity",
                "quantity": 1000,
                "unit": "kWh",
                "period": "2025",
                "data_quality": "invoiced",
                "evidence_ids": ["invoice-1"],
            }],
        },
    })

    assert result["request_id"] == "anne-test-001"
    assert result["status"] == "PRELIMINARY_ESTIMATE"
    assert result["result"]["total_tco2e"] == 0.469
    assert result["assessment_id"].startswith("CARBON-")
    assert result["human_review_required"] is True
    assert result["execution_mode"] == "in_process"


def test_taxonomy_request_keeps_missing_criteria_visible():
    result = handle_anne_request({
        "request_id": "anne-test-002",
        "operation": "taxonomy_screen",
        "input": {
            "framework": "TR_GREEN_TAXONOMY",
            "framework_version": "review-required-2026",
            "activity_code": "TEST-01",
            "activity_description": "Örnek faaliyet",
            "states": {"ACTIVITY_ELIGIBILITY": "YES"},
            "evidence": {"ACTIVITY_ELIGIBILITY": ["doc-1"]},
        },
    })

    assert result["status"] == "INSUFFICIENT_DATA"
    assert "UNKNOWN" in {item["state"] for item in result["result"]["criteria"]}
    assert result["human_review_required"] is True


def test_adapter_rejects_unknown_operation():
    with pytest.raises(ValueError, match="Desteklenmeyen operation"):
        handle_anne_request({
            "request_id": "anne-test-003",
            "operation": "run_arbitrary_code",
            "input": {},
        })


def test_adapter_rejects_missing_energy():
    with pytest.raises(ValueError, match="energy en az bir"):
        handle_anne_request({
            "request_id": "anne-test-004",
            "operation": "carbon_assess",
            "input": {"reporting_year": 2025, "energy": []},
        })

def test_adapter_rejects_string_instead_of_evidence_id_list():
    with pytest.raises(ValueError, match="evidence_ids metin listesi"):
        handle_anne_request({
            "request_id": "anne-test-005",
            "operation": "carbon_assess",
            "input": {
                "reporting_year": 2025,
                "energy": [{
                    "source": "electricity",
                    "quantity": 1000,
                    "unit": "kWh",
                    "period": "2025",
                    "evidence_ids": "not-a-list",
                }],
            },
        })

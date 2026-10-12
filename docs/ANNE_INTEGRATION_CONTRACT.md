# ANNE AI / VITA Intelligence — VITA-Engine Adapter Contract

**Status:** an in-process Python adapter exists in `api/anne_adapter.py`. This is not a live connection to a running ANNE runtime, and it is not an HTTP API.

## Core principles

1. Domain calculations and rules remain deterministic Python functions.
2. ANNE may collect inputs, select an allow-listed operation, explain outputs, and request missing evidence.
3. The AI layer must not alter calculated numbers or silently supply missing factors or criteria.
4. Every result carries a request/assessment ID, status, warnings, and review gate.
5. Legal or engineering approval is a separate human-review action, never inferred from an AI response.
6. Do not send secrets, personal data, or confidential facility data to an external model unless a separately approved deployment and data policy allows it.

## Implemented operation envelope

Request:

- `request_id`: non-empty string
- `operation`: one of `carbon_assess`, `tr_ets_precheck`, `taxonomy_screen`
- `input`: validated JSON-like operation payload

Response:

- `request_id`, `operation`, `status`, `result`, `assessment_id`
- `warnings`
- `human_review_required: true`
- `adapter_version`, `execution_mode: in_process`

Example:

```python
from api.anne_adapter import handle_anne_request

result = handle_anne_request({
    "request_id": "demo-carbon-001",
    "operation": "carbon_assess",
    "input": {
        "reporting_year": 2025,
        "energy": [{
            "source": "electricity",
            "quantity": 1000,
            "unit": "kWh",
            "period": "2025",
            "data_quality": "invoiced"
        }]
    }
})
print(result)
```

## Runtime connection still required

This adapter is a local callable seam for integration by an ANNE tool registry or orchestrator. A real deployment still needs a chosen runtime invocation path, dependency packaging, authentication/authorization if exposed over a network, timeouts, structured logging, deployment configuration, and end-to-end tests against the actual ANNE runtime. None of those are implied by the in-process adapter.

## Safety and domain boundaries

- Missing emission factors fail closed; no other year is silently substituted.
- Taxonomy outputs are generic screening results, not a complete authoritative legal criteria catalogue, formal alignment opinion, or certification.
- TR ETS results remain preliminary and require current-scope and transition-rule validation.
- Every operation requires human review before an external engineering, investment, or regulatory decision.

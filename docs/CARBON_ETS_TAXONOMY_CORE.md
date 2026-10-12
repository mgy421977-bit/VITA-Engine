# VITA-Engine Carbon, ETS and Green Taxonomy Core

**Status:** runnable deterministic screening core; not a regulatory filing or certification.

## What works today

- Carbon estimate from the configured emission-factor catalog, with an exact reporting-year lookup, Scope 2 electricity handling, factor source/status, warnings, deterministic calculation ID and timestamp.
- TR ETS preliminary-readiness adapter using the existing compliance rules engine. Missing capacity remains UNKNOWN; this is not an official scope decision.
- Separate checklist assessments for EU_TAXONOMY and TR_GREEN_TAXONOMY.
- Criteria states YES, NO, UNKNOWN, NOT_APPLICABLE; evidence IDs, notes, missing-evidence list, framework version and assessment ID.
- Stable orchestration seam in compliance/sustainability_core.py for a future API or ANNE AI / VITA Intelligence adapter.

## Important limits

- The taxonomy engine is a generic checklist engine. It does not contain a complete authoritative catalogue of EU or Turkish taxonomy activities/technical screening criteria and does not establish legal alignment.
- The framework_version must be explicitly provided. Use a review-required identifier until the current official text and criteria are validated by a qualified reviewer.
- YES is a self/reviewer-entered state, not independent verification. Even when all checklist items are YES and evidence IDs exist, the result remains POTENTIALLY_ALIGNED_REQUIRES_EXPERT_VERIFICATION.
- Carbon factors are only available for entries in the current code catalog. An unavailable year or factor raises an explicit error rather than silently substituting another year.
- Existing ETS screening uses preliminary logic and requires expert review of facility/activity scope, annexes, thresholds and transitional provisions.
- No live ANNE integration, public API, user interface, or production deployment is claimed by this module.

## Minimal usage

```python
from compliance import EnergyConsumption
from compliance.sustainability_core import CarbonAssessmentService, TaxonomyScreeningEngine

energy = [EnergyConsumption("electricity", 1000, "kWh", "2025")]
carbon_report = CarbonAssessmentService().assess(energy, year=2025)
print(carbon_report.to_dict())

engine = TaxonomyScreeningEngine()
taxonomy_report = engine.assess(
    framework="EU_TAXONOMY",
    framework_version="review-required-2026-10",
    activity_code="4.1",
    activity_description="Example activity — classification not validated",
    states={},  # unspecified criteria become UNKNOWN
)
print(taxonomy_report.to_dict())
```

Run tests:

```bash
python -m pytest -q
```

## ANNE AI / VITA Intelligence integration contract

Future orchestration should call the core as a deterministic tool and pass a structured payload containing:
- request ID, company/facility identifier and reporting period;
- framework and exact rule/catalog version;
- inputs and evidence IDs;
- output status, calculation/assessment ID, sources, warnings and missing evidence.

The AI layer may explain results and ask for missing data. It must not change numerical outputs, infer missing legal criteria, convert UNKNOWN to YES, or represent a screening result as a verified compliance opinion. Human reviewer approval remains a separate state and event.

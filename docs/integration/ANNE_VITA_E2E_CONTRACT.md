# ANNE -> VITA end-to-end integration contract

## Purpose
Define and regression-test the expected cross-component behavior for the intended
workflow: ANNE -> VITA Analyzer -> VITA Research -> VITA Design -> VITA Sim ->
ANNE decision/agency gate.

## Current status
The tests in `tests/integration/test_anne_vita_contract.py` are **contract-level
synthetic tests**. They run a deterministic reference harness; they do not import
or call a live ANNE runtime, and they do not prove the repositories are connected
at runtime. The next integration milestone is to replace each reference stage with
real adapters while preserving these assertions and the same workflow/case ID.

## Required invariants
1. Missing engineering inputs must not produce fabricated capacity, savings, or
   simulation output; return a missing-input request.
2. Fresh contradictory evidence invalidates the prior evidence basis and routes
   back to bounded research; do not silently choose one source.
3. A failed engineering check blocks downstream simulation and is never silently
   auto-corrected.
4. An execution request without explicit authority stops at review; no external
   action is performed.
5. Human review records reviewer, rationale, proposed action, and source digest.
   A review outcome is not execution authority.
6. Every stage event preserves the same workflow/case ID for traceability.

## Run
```bash
python -m pytest tests/integration/test_anne_vita_contract.py -q
```

## Promotion gate
Do not label the full ANNE/VITA flow as end-to-end integrated until tests call
actual repository/runtime adapters and a CI artifact shows the complete trace
through real stage implementations. Keep synthetic-contract results separate
from live integration results.

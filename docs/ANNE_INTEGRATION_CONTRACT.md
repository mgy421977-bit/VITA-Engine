# ANNE AI / VITA Intelligence — VITA-Engine Adapter Contract

This document specifies a future integration seam. It does not mean a live runtime integration exists.

## Core principles

1. Domain calculations and rules remain deterministic Python functions.
2. ANNE AI / VITA Intelligence can collect inputs, select a tool, explain outputs, and request missing evidence.
3. The AI layer must not alter calculated numbers or silently supply missing factors/criteria.
4. Every result carries a run/assessment ID, version, sources, warnings and explicit status.
5. Legal or engineering approval is a separate human-review action, never inferred from an AI response.

## Proposed tool envelope

Request fields:
- request_id
- operation: carbon_assess, tr_ets_precheck, taxonomy_screen
- reporting_period
- framework and framework_version when relevant
- validated domain input payload
- evidence references

Response fields:
- request_id
- status
- result
- calculation_id or assessment_id
- rule_version / framework_version
- sources
- warnings
- missing_evidence
- human_review_required

## Current implementation

The Python functions and result structures are available in compliance/sustainability_core.py. There is no API server, authentication, persistent evidence store, frontend connection, or live ANNE runtime adapter in this commit. Those are later engineering tasks.

# VITA-Engine — TÜBİTAK Ar-Ge ve MVP Hazırlık Dosyası

**Document status:** working draft; not a submitted application and not an eligibility decision.  
**Repository baseline:** `main` at `c58b7ef16cbb4a0d904e07db30da49772843cbe4`.  
**Purpose:** separate verified implementation from planned research and evidence still required.

## 1. Project summary

VITA-Engine is a proposed engineering decision-support platform for renewable-energy and resource-efficiency projects. Its current Python repository contains early PV screening, product and price catalogs, Excel price-template import/export, water-resource screening modules, and an explainable energy-consumption/TEP compliance assessment package.

The research objective should not be framed as “an AI that replaces engineers.” The testable objective is to develop a traceable workflow that combines catalog-grounded engineering calculations, explicit uncertainty and assumptions, evidence provenance, consistency checks, scenario comparison, and mandatory human engineering approval.

## 2. Current evidence and boundaries

### Present in the repository
- JSON-based panel, inverter and battery product data.
- Product identity separated from commercial price items.
- Excel import/export for the price catalog.
- Preliminary rooftop PV calculation and indicative BOM generation.
- Preliminary rainwater, greywater and wastewater calculations.
- TEP calculations, versioned factor metadata, threshold-rule evaluation and assessment output.
- Unit tests for catalog and compliance behaviours.

### Implemented as screening only
- PV annual production uses a specific-yield assumption; it is not a site-specific energy-yield simulation.
- BOM quantities are indicative, not construction-ready.
- Water-process assumptions are generic and require site, laboratory and local engineering data.
- Finance calculations are simple, undiscounted payback/ROI, not NPV or IRR.

### Not yet demonstrated as a complete product
- A production API or connected web UI calling all Python domain engines.
- A single end-to-end path from selected technical product to live price, validated design, reviewed BOM, quote and PDF report.
- A complete BESS sizing/dispatch/degradation engine in the main branch.
- Live runtime integration between ANNE and VITA-Engine.
- Independent validation against measured project datasets and a qualified engineering reviewer.
- Production security, deployment, observability and user-acceptance evidence.

## 3. Proposed R&D question

Can a deterministic, catalog-grounded engineering workflow with explicit uncertainty, post-calculation validation and human review reduce calculation inconsistencies and quotation preparation time compared with a documented manual baseline, without concealing missing data or overstating engineering certainty?

The project must answer this with a pre-registered evaluation protocol, not an unsupported performance claim.

## 4. Proposed measurable outcomes

Set baseline values during the first work package. Do not present targets below as already achieved.

1. **Calculation correctness:** 100% pass rate on a reviewed suite of deterministic unit and boundary cases.
2. **Traceability:** every engineering output records input assumptions, product codes, calculation version and warnings.
3. **Fail-closed behaviour:** missing or invalid critical inputs block a commercial-ready status.
4. **Benchmark agreement:** compare PV estimates against a qualified engineer's calculations and a suitable external model; report bias, MAE and MAPE where mathematically appropriate.
5. **Workflow efficiency:** measure quote-preparation time on the same anonymized test projects before and after using VITA.
6. **Human oversight:** record reviewer, review date, issues and approval status; no automatic construction approval or silent correction.
7. **Data integrity:** automated regression suite and documented CI evidence for every release candidate.

Targets and acceptance thresholds must be agreed with an independent technical reviewer after baseline measurements; do not claim they have already been achieved.

## 5. Work packages (indicative 9–12 month plan)

| WP | Period | Work | Deliverable / exit evidence |
|---|---|---|---|
| WP1 — Requirements and baseline | Months 1–2 | Use cases, data dictionary, threat/risk review, baseline projects and expert review protocol | Signed requirements, anonymized benchmark set, baseline report |
| WP2 — Engineering core hardening | Months 2–4 | Input validation, units, provenance, deterministic errors, regression tests | Versioned calculation API and test evidence |
| WP3 — Catalog-to-quote chain | Months 3–6 | Product/price consistency, BOM rules, margin/overhead separation, quote outputs | End-to-end demonstrator and reconciled test quotes |
| WP4 — BESS and scenario engine | Months 5–8 | Load-profile input, power/energy feasibility, assumptions, degradation and dispatch boundaries | Benchmark report and reviewed scenarios |
| WP5 — ANNE orchestration and review gate | Months 6–9 | Evidence packets, issue classification, human approval, traceable run IDs | Contract tests, event trace and misuse tests |
| WP6 — Pilot and commercialization | Months 9–12 | Pilot with consent, usability, performance, deployment/security review, pricing model | Pilot report, product roadmap and commercialization dossier |

Schedule is a proposal to be refined to the chosen TÜBİTAK call's eligible project duration and rules.

## 6. Risks and mitigations

- **Wrong engineering estimate:** fail-closed validation, site-specific inputs, independent engineering review and clear preliminary status.
- **Outdated/incorrect catalog or regulation:** source, effective date, verification status, owner and review cadence for every controlled record.
- **False precision in financial results:** no default capex/tariff or payback; disclose excluded costs and assumptions.
- **AI-generated unsupported statements:** separate evidence from inference, retain provenance and require human approval for commercial/engineering decisions.
- **Sensitive customer data:** data minimization, access control, consent, retention rules and anonymized test fixtures.
- **Scope creep:** limit first MVP to one high-value workflow (rooftop PV + BESS screening + catalog/BOM/quote) before adding every domain.
- **Overstated readiness:** label every feature as verified, prototype, planned or externally validated.

## 7. Commercialization hypothesis

Initial customers to validate: EPC companies, industrial energy consultants and facilities evaluating rooftop PV/BESS or resource-efficiency investments. Potential value is faster and more consistent preliminary feasibility and quote preparation with explicit assumptions and human review. Pricing, willingness to pay, sales cycle and measurable customer savings remain hypotheses requiring interviews and pilot evidence.

## 8. Evidence package required before submission

- Chosen call's current official application guide and eligibility rules.
- Company/applicant eligibility and incorporation details.
- Problem interviews and evidence of customer demand.
- Competitor and prior-art review; differentiation backed by evidence.
- Reviewed architecture and TRL/readiness assessment.
- Benchmark protocol, initial results and reproducible test reports.
- Work-package budget, personnel time, procurement rationale and eligible-cost mapping.
- IP ownership, open-source dependency/license review and data-protection plan.
- Pilot letters/LOIs if available, without implying a commitment that does not exist.
- Revenue model, go-to-market plan, financial projections and commercialization milestones.
- Team capabilities and external expert/advisor roles.

## 9. Application integrity

Do not describe planned work as completed, generic estimates as bankable forecasts, a prototype as production-ready, or synthetic contract tests as live ANNE integration. All performance claims must cite a reproducible test, dataset or signed expert review.

## 10. Release gate

A release candidate is not application evidence until the test suite passes, calculation assumptions are documented, known limitations are accepted by a qualified reviewer, and a benchmark report is attached. Passing software tests does not equal engineering certification, legal compliance or TÜBİTAK eligibility.


## 11. TÜBİTAK 2026/2 call snapshot (checked 12 October 2026)

This is a historical public-call snapshot, not a decision on applicant eligibility. As of 23 November 2026, the application and pre-registration deadlines listed below have passed. This document does not establish that any of these calls is currently open. Re-check the latest official announcements and PRODİS before committing to a route.

- **1507, 2026/2:** application window is listed as 20 July–11 November 2026; organization pre-registration deadline is 9 November 2026. This is the closest current route to assess if Vitavolt Global is a Türkiye-based SME-scale capital company and the proposed work qualifies under the call. Official page: https://tubitak.gov.tr/tr/destekler/destek/sanayi/ulusal-destek-programlari/cagri-1507-kobi-ar-ge-baslangic-destek-programi-2026-yili-2-cagrisi-acildi
- **1501, 2026/2:** application deadline is listed as 26 October 2026 and organization pre-registration deadline as 22 October 2026. Assess if the project/company profile and budget fit this broader industrial R&D route. Official announcement: https://tubitak.gov.tr/tr/duyuru/1501-sanayi-ar-ge-destek-programi-ve-1507-kobi-ar-ge-baslangic-destek-programi-2026-yili-2-cagrilari-acildi
- **1812 BiGG Yatırım, 2026/2:** the application window closed on 30 September 2026. The route also requires successful completion of Stage 1 with an implementing organization and eligibility to proceed to Stage 2. It is not a fresh direct application route for an applicant who has not completed Stage 1. Official page: https://tubitak.gov.tr/tr/destekler/destek/sanayi/ulusal-destek-programlari/cagri-bigg-yatirim-programi-2026-2-cagrisi-acildi

**Next action:** check whether a new call has opened and confirm company SME status, capital-company/legal entity requirements, prior supported-project count, PRODİS organization registration, project ownership/IP, and current call eligibility. Do not use the historical 2026/2 dates as live deadlines or assume eligibility from this software draft alone.

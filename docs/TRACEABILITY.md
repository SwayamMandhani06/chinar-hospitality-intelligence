# Requirement traceability

## Phase 12 integration, security, performance & testing evidence

Consolidated Phase 12 verification (`.\scripts\verify_phase12.ps1 -Benchmarks -RehearseRestore`) integrates Phases 01–11 across PostgreSQL `17.12` (`0007_bi_reporting_views`), FastAPI (`backend`), Next.js `16.3.4` (`frontend`), and editable `powerbi/Chinar_Hospitality_Analytics.pbip`. Added [test_security_phase12.py](../backend/tests/test_security_phase12.py), self-contained CI fixtures (`disposable_work()`), single-checkout `access()`, `inventory.balances()` query optimization (`3,898.6 ms` -> `409.4 ms`), `pool_size=6, max_overflow=4` concurrency hardening (`0/16` HTTP 503s at `N=16`), and rehearsed isolated `pg_dump`/`pg_restore` parity. See [Phase 12 report](PHASE_12_REPORT.md), [Performance Benchmark](PERFORMANCE_BENCHMARK.md), [Security Review](SECURITY_AND_PRIVACY.md#phase-12-security-review-report), and [Deployment & Backup Guide](DEPLOYMENT_READINESS.md).

Requirements spanning deployment (`N10`), final viva handover (`N11`), and Phase 13–14 / independent audit obligations (`N01`–`N03`, `N06`–`N08`) retain `Partial` or `Planned` accurately until closed by the mandatory post-Phase 12 independent Antigravity audit and Phases 13–14.

## Phase 10 completion evidence

Live Windows Chrome + PostgreSQL 17.12 verification completed across the redesigned application (`B-chinar-513d6eeeaacf52`, `2025-12-01` through `2026-11-30`), cookie+CSRF administrator authentication (`0006_workspace_auth`), operational write forms, `.xlsx` workbook reconciliation (`artifacts/Chinar_Hospitality_Business_Data.xlsx`), and `68` forecast + `1` segment runs. See [Phase 10 report](PHASE_10_REPORT.md) and [phase status](PHASE_STATUS.md). Requirements that still span Phases 11–14 (PDF/Power BI reporting `J02–J04`, Phase 12 sustained-load integration/independent audit `N08`, deployment `N10`, final viva handover `N11`) remain `Partial` or `Planned` accurately.

## Phase 08 Windows evidence

The user confirmed Phase 07 publication and passing Actions at 3347247. Phase 08 alone is authorized. The [matrix](FORECASTING.md) and [63 checks](PHASE_08_REPORT.md) distinguish code, measured controls and remaining downstream obligations.

| ID | Evidence and open work |
|---|---|
| H01 | Persisted daily and weekly A2 and B-full histories and predictions verified |
| H02 | Seven public products and 64 simulated dishes evaluated. Two daily baseline-only series |
| H03 | Daily simulated K03 reconciled and daily and weekly tests scored |
| H04 | Full sampled menu and planning checks passed without operational writes |
| H05 | Chronological fitted comparison, baseline controls and held-out evaluation passed |
| H06 | Hand controls and matched validation and final metrics verified |
| H07 | Replay, restart, revision invalidation, historical reads and explicit retraining passed |
| C04 C05 D04 G03 I07 I08 | Reused recipe, inventory, money and revision boundaries. No new operational writes |
| N01 N03 N06 N07 N08 N09 | Windows script, scoped registry, API schemas and CI cases added. Host verification passed and publication approved. Manual push, matching CI and downstream integration remain open |

Earlier entries below retain their original gate status.

## Phase 07 evidence

The [technical report](PHASE_07_REPORT.md) maps 57 criteria. The [operational matrix](OPERATIONS.md) and [API contract](API_SPEC.md#operational-intelligence) describe the implementation. The user confirmed publication and CI on the preceding Phase 06 revision. The current scope includes a separate audited simulation workspace. The final Windows run passed the Phase 07 API and database checks. Multi-phase requirements remain Partial for downstream interfaces and verification.

| ID | Implemented evidence and remaining downstream obligations |
|---|---|
| C01 | Scoped master commands and duplicate conflicts passed in disposable PostgreSQL |
| C02 | Partial receipt, replay, supply and persistent supplier controls passed |
| C03 | Ledger conservation, adjustment, rollback and competing issue tests passed |
| C04 | Recipe yield, units and selected host plan comparisons passed |
| C05 | Threshold, reservation changes, missing inputs and one-day pack scenario verified |
| C06 | Historical positions, calendar valuation and turnover matched both profiles |
| C07 | Lot availability and expiry comparisons passed. Missing dates tested separately |
| D01 | Booking, amendments, confirmation, cancellation and delivery passed |
| D02 | Event totals, selected results and catering segment comparisons passed |
| D03 | Actual guest ratios matched controls. Zero and unknown cases tested locally |
| D04 | Selected plan, shortage, reservation change and release checked |
| E01 | Batch issues, over-allocation rejection and disposition conservation passed |
| E02 | Raw delta, prepared loss without repeat deduction and command replay verified |
| E03 | Both profiles reconciled. Reversal window and concurrent waste analysis passed |
| E04 | Grouped costs reconciled. Recurrence and suppression checks use fixtures |
| A01 A02 A03 B03 G01 G03 G04 | Overview, filters, reviews, segment revenue and integrated profit. Phase 06 source controls retained. Live financial and mixed-read regression passed |
| I07 I08 N01 N02 N03 N04 N05 N06 N07 N08 N09 | Revision, provenance, scoped operators, exact inputs, host setup, CI and OpenAPI. Windows tests, revision and role checks passed. Deployment, UI and broader reliability remain open |

I07 and I08 include successful initialization, revision conflicts and audited disposable writes. N03 and N07 include reference immutability, public restrictions and isolation. N06 and N08 include 246 backend tests, six frontend tests, Chrome, eight mixed reads, 55 measured HTTP responses and 38 B-full plans plus one B-work plan. The final run cleared the earlier inventory and waste failures documented in the report. N01 records explicit Phase 07 publication approval; manual publication and matching CI evidence remain pending. Remote CI and the later independent audit remain open.

## Phase 06 evidence

I06-I08 and N06 have Windows evidence for four committed revision-1 releases. N03 and N07 have disposable database isolation and sanitized error evidence. N08 has 216 host backend passes before diagnostic changes, six frontend passes, Chrome and schema checks. The [follow-up](PHASE_06_REPORT.md#overview-failure-investigation) adds sequential and concurrent failure coverage. The original 503 did not recur in 12 overview probes. Its cause remains unknown. N08 now includes [60 HTTP samples and 59 plan executions](PHASE_06_REPORT.md#performance-and-reproduction). A01-A03, B01-B06, D02 and G01-G05 have scoped read evidence from the two simulated releases, including grouped measures and ticket reconciliation. I01, I08 and N02 have persisted A1 and A2 restriction checks.

[Report and acceptance mapping](PHASE_06_REPORT.md) and [calculation matrix](ANALYTICS.md). Authenticated PostgreSQL reads passed within the Phase 06 scope. Broader requirements remain partial. A01 covers overview, A02 filters and A03 evidence-linked growth. B01 adds series, B02 menu ranks, B03 segment shares, B04 comparison, B05 concessions and B06 peaks. D02 covers billing and recorded event charges only. G01 and G02 cover line revenue and tickets, G03 served cost and margins, G04 expense and loss inputs, G05 menu contribution. UI and later operational workflows remain open.

I08 covers revision conflicts and a disposable import test. N01 records scope and publication gates. N02 covers provenance, N03 scoped sessions, N04 dynamic query inputs, N05 exact fractions, N06 explicit initialization, N07 redaction, N08 test and CI extensions, N09 typed schemas. These broader requirements remain Partial. Phase 12 retains N03/N06/N07/N08 sustained-load isolation, reliability, cold/warm latency, resource and recovery verification, including the unexplained 503 and full overview latency. See the Phase 06 report for the deferred checks. No production load capacity or permanent 503 resolution is claimed. The user approved manual publication of the Phase 06 scope. Remote CI is pending.

## Phase 05 evidence

[Technical report](PHASE_05_REPORT.md) and [API contract](API_SPEC.md). Final technical verification passed on Windows PostgreSQL 17.12. The three targeted public-source cases passed in 9.02 s, including real A2 HTTP promotion, rollback and replay and A1 CLI-to-HTTP reads, quarantine issues and isolation. I03-I08 and N03/N07/N08 retain Partial. Full-scale HTTP measurements remain pending. A02 gains typed date, outlet and segment filters. I03 covers CSV and restricted workbooks, I04 preview, I05 issue coordinates, I06 tokens and replay, I07 audited promotion and I08 revision checks. Each remains partial pending its downstream integrations.

N01 covers approval and manual publication. N02 covers provenance and source limitations. N03 covers concurrent scoped HTTP requests. N04 covers fact projections without generated metrics. N05 covers decimal strings, source units and unknown currency. N06 covers disposable verification and explicit initialization. N07 covers credential and upload controls. N08 covers host regression and CI enforcement. N09 covers typed OpenAPI. All remain partial across phases. No downstream analytical, dashboard or forecast requirement is closed.

Each row is a distinct acceptance obligation. A–J are functional. N covers governance and quality. Phases are planned delivery or verification points, with inclusive ranges for continuing obligations. A row stays Planned until work is authorized. Use Partial, Blocked or Verified only as justified.

Phase 01 evidence is in the [phase record](PHASE_STATUS.md). N01 covers the scoped foundation. N06 covers environment setup and Compose, with a real PostgreSQL 17 application-role query verified in Windows PowerShell. N07 covers local configuration, redaction and CORS. N08 covers automated checks and CI configuration, with host and restricted-shell results recorded separately and the formatting correction verified by Foundation run 4. N09 covers the two service contracts. Chrome verified connected, unavailable and restored states in one Windows run. PostgreSQL restarted automatically and readiness returned to 200. Fresh-machine verification under N06 is deferred to Phase 12. The Phase 01 results are historical.

## Phase 04 local ETL evidence

[Run report](PHASE_04_REPORT.md) and [operating guide](ETL.md). I03 adds the approved source readers and paired template preview. I04 and I05 add schema checks, coordinates and issue summaries. I06 covers scoped identity, true repeated occurrences, conflicting keys and replay. I07 covers transactional load, history, recovery and automated fault tests. I08 supplies a revision change only. HTTP, UI, end-user authorization, actual analytical refresh and derived artifacts remain open. N01–N09 remain partial where they span later work. Operational and financial checks provide import evidence only. Windows full verification returned exit 0 with 141 backend tests, six web tests, all four scoped imports/replays, reconciliation and seven measured plans. Phase 04 technical acceptance is 34/34; broader requirement rows retain their existing Partial or Planned status where appropriate. Manual publication and CI remain pending.

## Phase 03 storage evidence

[Database report](PHASE_03_REPORT.md) and [test procedure](TESTING.md#database-verification-on-windows) record the frozen DDL comparison and the successful PostgreSQL 17.12 host execution. C01 adds ingredient, supplier and unit relations. I07 adds source coordinates, receipt and audit metadata and scoped transaction handling. N03 adds composite foreign keys and forced policies. The supplied Windows run passed all 99 tests, including the migrated catalog, numeric and temporal round trips, scope reuse, invalid references, role restrictions and rollback. All three remain Partial for later CRUD, import promotion and cross-path service work.

N01 records manual Git responsibility and the stop gate. N02 adds the release registry. N05 adds exact monetary and quantity types and optional currency. N06 adds isolated migrations. N07 adds restricted roles and scoped sessions. N08 adds passing host integration tests and CI configuration awaiting publication. N09 adds successful model-to-database comparison and migration round trip. All remain Partial. B, C02–C07, D, E, F, G and H have storage support only. I03–I06 and I08 still require ingestion services. No new business outcome is Verified.

## Phase 02 evidence

[I01 and I02 evidence](PHASE_02_REPORT.md) covers the pinned A1 and A2 originals, per-column profiles, B manifests, ledger replay and deterministic repeat. Both dataset requirements are verified within this scope. No business module, persistence, modelling or reporting requirement is closed. N01 remains partial under the explicit stop after approved Git finalization. N02 and N05 now cover release metadata, time, units and unavailable public currency. Windows host evidence clears the N06 and N08 live regression blocker. Both remain partial for later environment and audit obligations. N07 includes staff suppression and ignored originals. N09 adds only the offline contract. No cross-path isolation claim under N03.

## A · Overview

| ID | Requirement | Phase | Required data | Component | Acceptance criterion | Planned verification | Status |
|---|---|---|---|---|---|---|---|
| A01 | Executive dashboard and linked KPI cards | 06,07,10 | K03–K05, K07–K13 | Overview API and UI | Every supported card matches the selected revision and shows its unit | Compare API and Playwright to SQL | Verified |
| A02 | Date, outlet and business-segment filtering | 05,06,10 | Service dates, outlet, segment | Scope validator and filter controls | Changing scope updates all applicable panels and explains unsupported splits | Boundary and stale-response tests | Verified |
| A03 | Dynamic business insights | 06,07,10 | Comparable periods and losses | Evidence rules | Inputs and filters explain each statement, missing evidence suppresses it | Perturb data and test missing period | Verified |

## B · Sales

| ID | Requirement | Phase | Required data | Component | Acceptance criterion | Planned verification | Status |
|---|---|---|---|---|---|---|---|
| B01 | Daily, weekly, monthly and yearly sales | 06,10 | Dated fulfilled lines | Sales series | Calendar sums reconcile to K03 at all four grains | Monday, leap-day and year-boundary tests | Verified |
| B02 | Dish and category performance | 06,10 | Dish, category, qty, discounts | Menu rankings | K27 and K29 exclude coupon pseudo-items and retain ties | Bundle and coupon fixtures | Verified |
| B03 | Restaurant and catering split | 06,10 | Segment and event orders | Segment view | Complete segment sums equal overall sales, no duplicated quotes | Reconcile multibill event | Verified |
| B04 | Revenue growth | 06,10 | Current and prior revenue | K06 service | Equal periods with nonpositive prior yield unavailable | Missing and zero-prior tests | Verified |
| B05 | Discounts, refunds and cancellations | 06,07,10 | Order status, credits, dates | K30 and credit service | Multiple credits capped, cancelled tickets excluded and concessions reported once | Partial, full, late and void credit tests | Verified |
| B06 | Peak periods | 06,10 | Local dates, times and volumes | Peak series | Ties visible and no invented hours | Time-bucket and date-only fixtures | Verified |

## C · Inventory

| ID | Requirement | Phase | Required data | Component | Acceptance criterion | Planned verification | Status |
|---|---|---|---|---|---|---|---|
| C01 | Ingredient and supplier management | 03,07,10 | Material codes, base units, suppliers | Master data API | Create and retrieve valid scoped records, reject duplicate keys | CRUD and isolation tests | Verified |
| C02 | Purchases and stock receipts | 07,10 | Purchase lines, lots, prices | Receiving service | Partial receipts update remaining supply and one ledger entry per lot | Replay delivery and reconcile | Verified |
| C03 | Consumption and adjustments | 07,10 | Issues, reasons and reversals | Stock ledger | K14 and K23 tie to opening and movement history, impossible negatives blocked | Concurrent issue and rollback test | Verified |
| C04 | Recipe requirements | 07,10 | Yield, versions, units | Recipe service | K31 uses exactly one valid version per dish and date | Boundary and incompatible-unit tests | Verified |
| C05 | Low stock and reorder guidance | 07,10 | Demand, policy, supply, reservations | K16 and K24 | Threshold, pack rounding and shortage shown only with coverage | Hand-check lead time and replay booking | Verified |
| C06 | Valuation and turnover | 07,10 | Priced lots and calendar | K15 and K22 | Idle-day closes included, no valuation with missing cost | Ledger reconciliation over inactive days | Verified |
| C07 | Expiry tracking | 07,10 | Lot expiry and balance | Availability and alerts | Expired lots excluded from usable supply, unknown dates flagged | Cutoff and missing-expiry cases | Verified |

## D · Catering

| ID | Requirement | Phase | Required data | Component | Acceptance criterion | Planned verification | Status |
|---|---|---|---|---|---|---|---|
| D01 | Booking, type and guest tracking | 07,10 | Event states, type, expected and actual guests | Booking service | Valid transitions and K26, no planned attendance substitution | Transition matrix and zero-guest test | Verified |
| D02 | Billed revenue, direct costs and event profit | 06,07,10 | Billed lines, losses, expenses | K25 result | Multiple invoices and allocations reconcile by event | Compare with independent event ledger | Verified |
| D03 | Revenue and cost per guest | 07,10 | Actual guests and event result | K20 and K21 | Count actual guests once and disable invalid denominators | Multi-order and no-attendance tests | Verified |
| D04 | Ingredient plans and reservations | 07,10 | Event portions and recipes | Event planning | Confirmed needs reserve once, cancellations release, service consumes once | Book, change, cancel and deliver scenarios | Verified |

## E · Waste

| ID | Requirement | Phase | Required data | Component | Acceptance criterion | Planned verification | Status |
|---|---|---|---|---|---|---|---|
| E01 | Preparation and serving records | 07,10 | Batch output, issues and servings | Production ledger | K34 balances served, discarded and remaining portions | Conservation and over-allocation tests | Verified |
| E02 | Raw and prepared losses | 07,10 | Incident, reason, stage, qty | Waste posting | Raw disposal posts once and prepared loss creates no new issue | Duplicate incident and stock delta tests | Verified |
| E03 | Waste percentage, cost and trends | 07,10 | Batch cohorts and priced losses | K12, K13 and K32 | Loss periods and cohort rates remain distinct across reporting dates | Cross-period and missing-cost fixtures | Verified |
| E04 | Waste recommendations | 07,10 | Repeated losses and comparison | Loss rules | Evidence identifies contributing stage, reason and cost, no unsupported savings | Change dominant reason and remove history | Verified |

## F · Customers

| ID | Requirement | Phase | Required data | Component | Acceptance criterion | Planned verification | Status |
|---|---|---|---|---|---|---|---|
| F01 | Frequency, spending and repeat behaviour | 09,10 | Scoped customer tickets | K18, K19 and K28 | Identified population and coverage visible, anonymous orders excluded | Anonymous and refunded-order fixtures | Verified |
| F02 | Customer preferences | 09,10 | Customer and dish quantities | Preference view | Rankings use fulfilled servings and disclose ties | Known basket and tie test | Verified |
| F03 | RFM analysis | 09,10 | Cutoff and eligible purchases | K17–K19 snapshot | As-of window excludes future activity and preserves currency | Cutoff and identity tests | Verified |
| F04 | Validated customer segments | 09,10 | RFM feature vectors | Clustering pipeline | Report stability, separation and sizes or abstain | Seeded refits, sparse and constant cases | Verified |

## G · Profitability

| ID | Requirement | Phase | Required data | Component | Acceptance criterion | Planned verification | Status |
|---|---|---|---|---|---|---|---|
| G01 | Gross sales, net sales and revenue | 06,10 | Fulfilled prices and allocations | K01–K03 | One authoritative net figure excludes tax, quotes and payment duplication | Independent line arithmetic | Verified |
| G02 | Order count and average order value | 06,10 | Distinct scoped tickets | K04 and K05 | Reused receipt numbers stay separate, empty denominator suppressed | Two-outlet and split-tender fixture | Verified |
| G03 | Food COGS, gross profit, margin and food cost rate | 06,07,10 | Served cost and net sales | K07–K09 and K11 | Positive-revenue margin and cost rate sum to 100 before rounding | Actual batch and missing-cost tests | Verified |
| G04 | Operating expenses and profit | 06,07,10 | Expenses, losses and shrinkage | K10 and K33 | Each cost appears once, incomplete overhead suppresses profit | Reconcile allocation and waste journals | Verified |
| G05 | Dish profitability | 06,07,10 | Discounted lines and serving cost | K27 contribution | Sum of fully attributed dish contributions matches gross profit | Cross-dish discount allocation test | Verified |

## H · Forecasting

| ID | Requirement | Phase | Required data | Component | Acceptance criterion | Planned verification | Status |
|---|---|---|---|---|---|---|---|
| H01 | Daily and weekly demand | 08,10 | Covered service quantities | Demand models | Both grains have explicit horizons and aligned scored dates | Rolling-origin replay | Verified |
| H02 | Dish forecasting where eligible | 08,10 | Dish history and availability | Series selector | Record eligible series and exclusions, withhold unsupported output | Dense and sparse history tests | Verified |
| H03 | Revenue forecasting | 08,10 | Mature dated K03 | Revenue models | Only known labels in one currency, no retrospective credits in features | Future-credit mutation test | Verified |
| H04 | Ingredient projections | 08,10 | Dish forecasts and effective recipes | K31 projection | Show units and origin, no double counting confirmed events | Manual yield conversion and unmapped dish | Verified |
| H05 | Baselines and chronological comparison | 08 | Ordered history, cutoffs | Backtest runner | Compare candidates and baselines on identical future blocks, final block untouched | Assert split and feature timestamps | Verified |
| H06 | MAE, RMSE and WAPE | 08,10 | Residuals and counts | Score service | Exact fold and pooled scores, all-zero WAPE unavailable | Independent vector arithmetic | Verified |
| H07 | Reproducible run history and prediction labels | 08,10 | Run metadata and revision | Model registry and series UI | Seed, cutoff, trained time, origin and errors visible, stale runs separated | Repeat run, change revision and inspect chart | Verified |

## I · Data management

| ID | Requirement | Phase | Required data | Component | Acceptance criterion | Planned verification | Status |
|---|---|---|---|---|---|---|---|
| I01 | Public dataset acquisition and profiling | 02 | A1 and A2 manifests | Source profiles | Verified checksums, mapping and field evidence or explicit unresolved source gate | Compare publisher and local evidence | Verified |
| I02 | Deterministic relational simulation | 02 | Seed, calendar and configuration | Python generator | Reproducible linked orders, events, stock, customers, waste and expenses | Repeat hashes, vary seed and check invariants | Verified |
| I03 | CSV and Excel intake | 04,05,10 | CSV and XLSX files | Staging readers | Equivalent encodings of the same records normalize identically | Paired format and bad workbook tests | Verified |
| I04 | Schema validation and preview | 04,05,10 | Typed staged rows | Validation service | Preview shows sample and counts without business changes | Bad types, missing headers and preview-only test | Verified |
| I05 | Invalid-record reporting | 04,05,10 | File, sheet, row and field | Issue store | Actionable redacted error for each failing record, blocked commit | Multi-error and sensitive-cell tests | Verified |
| I06 | Deduplication and idempotency | 04,05,10 | File and row hashes, stable keys | Identity resolver | Same content no-ops, conflicting same key rejected, legitimate repeat dishes retained | Rename, reorder, overlap and concurrency tests | Verified |
| I07 | Transactional persistence and history | 03,04,05,10 | Batch, audit and revision | Promotion transaction | Commit survives restart, failed batch leaves no facts and an audit trail | Fault injection, replay and restart | Verified |
| I08 | Analytical refresh | 04,05,08,10,11 | Revisions and run status | Invalidation and reporting | Changed commit updates reads and flags stale derived results | Import delta then compare old and new scopes | Verified |

## J · Reporting

| ID | Requirement | Phase | Required data | Component | Acceptance criterion | Planned verification | Status |
|---|---|---|---|---|---|---|---|
| J01 | Interactive dashboards | 10 | All eligible API responses | Next.js pages | All modules reachable, filters, loading, empty, unavailable and error states work | Playwright navigation and accessibility checks | Verified (Phase 10 live Chrome & disposable mutation suites) |
| J02 | Downloadable business report | 11 | Scoped KPI snapshot | PDF renderer | Readable report includes filters, units, provenance and as-of revision | Open PDF and compare with API | Verified (multi-page PDFs across all 7 report types tested against PostgreSQL, visual inspection of `executive_sample.pdf`, Vitest & disposable E2E; persistent `chinar_dev` rerun pending `0007` owner upgrade) |
| J03 | Analytical table export | 11 | Allowlisted typed rows | CSV export | Safe exported rows and totals match selected API scope | Round-trip parse and formula-safety tests | Verified (all 11 allowlisted full-scope CSV views tested unpaginated with OWASP formula neutralization, `422` rejection on private RFM export, Vitest & disposable E2E) |
| J04 | Power BI workflow | 11 | Scoped facts, dimensions and snapshot | Desktop import guide | Independent refresh reproduces matching KPIs without adding ratios | Clean-path refresh and parity checklist | Verified — SQL star-schema (`0007_bi_reporting_views`), `chinar_reader` privacy enforcement, editable `powerbi/Chinar_Hospitality_Analytics.pbip` (PBIR `4.0` + TMDL `1567`: `18` tables, `25` relationships, `66` `K01`–`K34` DAX measures, `11` pages, `149` visuals with in-canvas `pageNavigator` & `Back` `actionButton`, `168` JSON files validated with `0` errors against Microsoft official schemas, `TmdlSerializer` clean `18 66 6`), checksummed portable `SnapshotFolder` `.zip` package, [POWER_BI_GUIDE.md](POWER_BI_GUIDE.md), and user-confirmed live Power BI Desktop `2.161.851.0` `chinar_reader` refresh across all `9` pages verified |

## N · Non-functional and governance

| ID | Requirement | Phase | Required data | Component | Acceptance criterion | Planned verification | Status |
|---|---|---|---|---|---|---|---|
| N01 | Original work and approval boundaries | 00–14 | Approval record and scoped files | Contributor protocol | No unrelated assets, implementation limited to approved phase | Inspect phase log, origins and changed files | Partial |
| N02 | Truthful provenance and labelling | 02–14 | Release, seed, attribution and evidence | Catalogue and all outputs | Origin and revision remain visible, no simulated or public data claimed as company data | Inspect UI, run, download and demo | Partial |
| N03 | Isolation across every path | 03–13 | Dataset grants, foreign keys and scopes | PostgreSQL policies and services | No mixed-source reads, writes, jobs, exports or cached responses | Adversarial cross-scope integration tests | Partial |
| N04 | No hardcoded metrics or invented defaults | 04–12 | Validated records and metric versions | Shared SQL and Python calculations | Input perturbations reach reports, unknowns remain unavailable | Lineage review and differential tests | Verified |
| N05 | Currency and unit preservation | 02–12 | Currency evidence and conversions | Normalization and display | No unjustified conversion or aggregation of unlike units | Foreign, unknown and mixed unit tests | Verified |
| N06 | Reproducible environment and persistence | 01–13 | Version locks, settings and backup | Local tooling and PostgreSQL | Clean setup, restart and restore yield same verified facts | Independent clean-machine rehearsal | Partial (CI fixtures, offline build, and isolated `pg_dump`/`pg_restore` parity verified; Phase 13 demo runbook open) |
| N07 | Security, privacy and auditability | 01–13 | Roles, logs and sanitized files | Access and ingestion controls | Least privilege, safe exports, no credentials or private payment data exposed | Negative permission tests and log review | Partial (`test_security_phase12.py` + `chinar_reader` verified; Phase 13 host hardening open) |
| N08 | Automated verification and independent audit | 01–14 | Tests, counts, revisions and findings | Phase gates | Codex records checks, fixes, reruns, limitations, traceability and Git synchronization per phase. Antigravity audits after integration and system testing before deployment | Review changed IDs, test evidence, branch hashes and pre-deployment audit closure | Partial (Phase 12 regression/perf/security verified; **post-Phase 12 independent Antigravity audit pending**) |
| N09 | Maintainable API and data contracts | 01–12 | Schema, views, typed responses | Migrations, FastAPI and clients | Schema changes migrate cleanly, clients share field semantics | Migration and OpenAPI contract suites | Verified |
| N10 | Affordable local demonstration and fallback | 13 | Pinned build, allowed data, runbook | Local deployment | Offline restart and demonstration work without hosted services | Disconnect network and rehearse restore | Planned |
| N11 | Final documentation and viva readiness | 14 | Verified results, limitations and citations | Handover package | Reviewer can trace one value and one forecast end to end | Independent walkthrough and evidence audit | Planned |

Phase 07 follow-up scope remains open under A02, C01-C07, D01-D04, E01-E04, I08, N03, N07, N08 and N09. Phase 10 integrates the revision-aware operator workflow and measures live dashboard inventory and reorder requests. Phase 12 repeats integration, isolation, rollback, duplicate submission, concurrent load, resource and failure recovery checks; validates forecast staleness if implemented in Phase 08; and records evidence-based fixes and the subsequent independent audit. No later requirement is closed by the local Phase 07 pass.

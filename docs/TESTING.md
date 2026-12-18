# Verification and independent review plan

Phase 00 checks the planning package only. This file defines future tests. No application tests have been executed. The [matrix](TRACEABILITY.md) lists the obligation and the [roadmap](ROADMAP.md) identifies when each suite becomes applicable.

## Test levels and oracles

| Level | Method | Required evidence |
|---|---|---|
| Source and generator | Verify source SHA-256 and column profile. Repeat seeded generation and vary one driver. | Identical canonical content for identical inputs, distinct scenario for changed inputs, no orphan keys, impossible dates, negative stock or double billing. |
| Unit and property tests | pytest with small independently calculated fixtures, decimal and unit boundaries | Every KPI has known, missing and applicable zero cases. Ratios recomputed from components. Test stable rounding and full or partial credits. |
| Database integration | Real disposable PostgreSQL, Alembic upgrade and controlled rollback, multiple sessions | Keys and row policies hold for non-owner roles. Competing imports, reservations and issues serialize. Failed transitions leave no facts. |
| Files and HTTP | Shared import service, FastAPI contract and authorization tests | Equivalent CSV and XLSX, invalid row coordinates, late duplicate, conflicting key, expired preview, failed commit, retry, replay, restart and historical revision evidence. |
| Forecast and segmentation | Freeze cutoffs, perturb future observations and refit under fixed seeds | Earlier features and predictions unchanged. No shared future transformations. Baseline, scores, stability and abstention recorded. |
| UI and system | Vitest components plus Playwright with real service and database | Filter, import, scope switch during pending request, unsupported KPI, error recovery, labels, keyboard navigation, readable responsive charts and persistent changes. |
| BI and recovery | Refresh scoped exports on another path and restore a backup into an isolated instance | Compare IDs, revision, filters, rounding, distinct tickets and totals across SQL, API, web, PDF, CSV and Desktop. Confirm trend drill-down cannot sum percentages. |

## Independent arithmetic examples

The following are hypothetical unit-test inputs only. They are neither demo data nor measured results.

- Two completed tickets have gross 100 and 50 in one currency. The first has discount 10 and posted credits 5 and 15. A separate cancelled ticket contributes nothing. Expected gross 150, net revenue 120, count 2 and AOV 60. Duplicate tender rows must change none of these. With food cost 48, gross profit is 72, margin 60% and food cost 40%. With expenses 20, loss cost 5 and evidenced zero shrinkage, operating profit is 47. Remove cost evidence and profit becomes unavailable.
- An opening of 10 base units plus receipt of 5, issue of 8 and raw loss of 1 leaves 6. At cost 2 per unit, the issue costs 16. If it yields eight portions with six served and two discarded, served cost is 12, prepared waste is 4 and combined waste cost is 6. The prepared waste creates no new movement. Closed-batch waste is 25%.
- One delivered event bills two orders totalling 120 with 10 actual and 12 expected guests. Direct cost 70 implies revenue per guest 12, cost per guest 7, profit 50 and attendance variance −2. Zero or absent attendance disables per-guest measures. Cancelled events with actual prep losses retain those period costs.
- Actuals 0 and 4 versus predictions 1 and 3 give MAE 1, RMSE 1 and WAPE 50%. With all-zero actuals WAPE is undefined. Unequal fold sizes require pooled sums. A released dataset revision invalidates the prior current run.

## High-risk paths

1. Import a valid batch, retry with renamed files, repeat with reordered rows, race two confirmations, alter a committed key and inject failure after parents. Assert one changed revision, correct no-op receipts, explicit conflicts and separate audit failures.
2. Reuse identical natural IDs in public and simulated datasets. Attempt cross-scope writes, pooled reads, mismatched report requests, cursor reuse and stale UI responses. Expect no foreign data. Test missing scope and non-owner database roles directly.
3. Verify month and year boundaries, week starts, late credits, complete versus unknown dates, identity gaps, currency mismatch, closures, overlapping recipes, unknown conversion, expiry, prep carryover and event allocation. Missing evidence must suppress dependent outputs only.
4. Change a valid source amount and trace the delta through committed facts, refreshed views, API, web, exports and a new reporting snapshot. Ensure the old snapshot remains attributable and stale runs stay historical.
5. Record row volume, hardware, import duration, peak memory, query plans and response times on the review machine. Define acceptable demo timings before load tests. A timeout or memory failure requires a fix or explicit limitation.

## Execution and evidence policy

Use the project-local locked tools after their phases exist. Typical commands from the relevant package root are `python -m pytest -q`, `npx vitest run`, `npm run build` and `npx playwright test`. Run database tests against an isolated disposable target only. Never reset a user's working data. A skipped suite is unverified. A phase with no meaningful executable check cannot pass by generated content alone.

Codex leads development, testing and verification throughout the project. For every phase record date, revision, changed IDs, configuration digest, commands and working directories, process exit codes, passed/failed/skipped counts, evidence path, defect, fix, rerun and remaining risk in [phase status](PHASE_STATUS.md). Update matrix rows accordingly. Automated tests, acceptance checks, regression testing and documentation remain mandatory. Review staged changes and verify the push under the [Git workflow](../AGENTS.md). Stop for explicit user approval before starting another phase.

## Independent audit

Antigravity may investigate complex issues earlier. Routine phase reviews do not require an independent audit. After Phase 12 integration and system testing, run a comprehensive independent Antigravity audit before Phase 13 deployment. Supply the tested revision, clean setup steps, data scopes, source hashes, expected invariants, traceability and test results. Review data isolation, financial reconciliation, time leakage, security, recovery and reporting parity. Record findings separately from Codex checks. Codex must fix blockers, rerun affected suites and document closure against the release revision. Reassess affected audit findings if that revision changes. Any mixed data, fabricated result, leakage, destructive replay or unexplained reconciliation difference blocks release.

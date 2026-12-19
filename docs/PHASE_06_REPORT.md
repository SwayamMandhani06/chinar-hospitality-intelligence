# Phase 06 | Sales, revenue and profitability

19 December 2026

**Technical PASS. Manual publication approved and pending.** The user reviewed the successful Windows verification and explicitly approved Phase 06 for publication. All 47 scoped criteria are accounted for by the evidence and limitations below. The earlier HTTP 503 did not recur. Its underlying cause remains unknown. Later phases and remote CI remain separate gates.

## Starting point and authority

The user confirmed Phase 05 publication and successful Actions, then authorized Phase 06 only. The checkout began clean on main at 6f25970fd8f0db878cb85045364e9bd746c5b90e with the expected SwayamMandhani06/chinar-hospitality-intelligence origin. The cached tracking ref matched. The GitHub CLI could not connect to api.github.com. Remote synchronization and the run for that commit are user-reported. No fresh remote result inferred.

The [previous report](PHASE_05_REPORT.md) records 173 distinct passing cases across a 171-test suite and three targeted passes with one overlap. The 31 API cases are included. The final A1 CLI to HTTP and A2 HTTP rollback, promotion and replay checks resolved the earlier public fixture limitation. Historical evidence also includes PostgreSQL 17.12, six web tests, one Chrome check, migration comparisons, 40 paths and 128 local links. Full HTTP latency was still open. [Phase 04](PHASE_04_REPORT.md) documented 3,621,503 input records across independent releases and initial query plans. The historical runs used disposable databases.

## Environment and development state

The user supplied Windows results for PostgreSQL 17.12 after resolving owner authentication. All four receipts were committed at revision 1 in chinar_dev. Canonical counts were B-small 12,115, A1 1,123,846, A2 5,328 and B-full 2,113,354. These counts establish import state only. Preserve each release separately. The host reported 216 backend and six frontend passes, successful migrations and schema checks, lint, TypeScript, production build, Chrome and whitespace checks before the diagnostic changes.

## Overview failure investigation

The host transcript contains request 45a6bc1f26b8412ab59f98fd732b0ff7 only in the HTTP 503 assertion. The verifier configured warning-level Uvicorn logging while request events used INFO. The middleware maps SQLAlchemy exceptions to 503. The transcript does not identify the release, SQLSTATE or failing statement. Concurrency alone cannot establish the cause.

Two workers share an engine with three pooled connections, two overflow slots and a two-second checkout timeout. Each authorized request finishes its preliminary scoped session before opening a repeatable-read snapshot with transaction-local dataset selection, operator and forced RLS checks. The connection default is three seconds per statement and access sets ten seconds locally for reads. These settings and all authorization and financial rules remain unchanged.

Changes in backend/app/main.py and scripts/verify_analytics.py expose sanitized 503 events with request ID, release, elapsed time and a fixed query label where recognized plus SQLSTATE or pool timeout. The verifier checks each overview sequentially then preserves both concurrent rounds and raises collected assertion failures. backend/tests/test_analytics.py exercises six loopback 503s with injected pool and cancellation failures and checks redaction. This verifies diagnostics only. scripts/verify_analytics.ps1 adds read-only resume without provisioning or the full regression suite.

On Windows AMD64 Python 3.12.10, docker compose ps failed with a missing engine pipe and Docker Desktop could not start from this environment. python -m scripts.api_data and the PowerShell -Resume run both exited 1 on a connection timeout at 127.0.0.1 port 5433. The latter verified all four source inventories first. No reset or import ran. The later Windows run below completed the outstanding checks.

From backend, python -m ruff check . ../scripts passed after wrapping one test line. python -m pytest -q tests/test_analytics.py tests/test_api.py tests/test_resources.py -m "not integration" --tb=short exited 0 with 86 passes, one deselection and one Starlette deprecation warning. A local scripts.analytics_reference.reference and expected check exited 0 for both B releases. Exact K01, K02, K03, K07, K08, K29, discounts and refunds summed to their source controls by day, month, outlet, segment, dish and category. B-full covered 731 days, 24 months, three outlets, two segments, 64 dishes and eight categories. These checks used simulated CSV sources only.

The broader python -m pytest -q --tb=short -k "not integration or test_public_fixture_validation" run exited 0 with 170 passes, 47 deselections and one existing warning in 21.12 seconds. The 86 targeted passes overlap this run. PowerShell rejected -Resume combined with -InitializeMissing before setup. Git whitespace checks passed with an empty index.

The [host verifier](../scripts/verify_analytics.ps1) targets chinar_dev using chinar_app. Its explicit initialization option checks for missing roles on a fresh target, invokes the existing CLI for missing releases only, preserves committed imports and checks the resulting records. Owner credentials stay local. The CLI handles upgrade and drift checks. B-small, A1, A2 and B-full retain independent dataset IDs. Routine CI needs only disposable fixtures.

## Implemented read contract

The [matrix](ANALYTICS.md) gives grain, source fields, dates, costs, applicability, exclusions, denominator policy and traceability. The [API contract](API_SPEC.md#historical-analytics) details filters and response models. The [router](../backend/app/analytics/router.py) uses the existing bearer, release allowlist, runtime role, grants, active fingerprint and forced RLS. Each request is a repeatable-read snapshot. A committed receipt is required. Missing or stale business revisions return 409.

| Read under /api/v1/datasets/{dataset_id} | Scope and check |
|---|---|
| /overview | Executive sales, tickets, concessions, tax, serving costs, expense and operating measures plus comparable prior. Public scopes return evidence only. |
| /insights | Prior and current revenue, absolute change and K06 with positive base. Evidence link fixes revision. No inference across gaps. |
| /sales/trends | Local half-open daily, Monday weekly, monthly, quarterly and yearly buckets. Explicit partial, missing, outside and covered empty states. |
| /sales/menu | Dish or category with qualifying tickets, units, shares and K27. Rank by quantity, revenue or gross profit before bounded output. Ties flagged. |
| /sales/peaks | Hour, weekday, weekend or month of year. Tied positive maxima on complete evidence only. No A2 hours. |
| /profitability | Total, outlet, segment or expense kind. No unverified segment or menu operating result. |
| /orders/{id} | Scoped, redacted ticket with line prices, served quantities and posted credits. |

SQL first collapses posted refunds by original line. It groups eligible lines to tickets within dimension before counting orders. K01 uses the historical line extension. K02 and K03 deduct allocated discount and capped posted credits once, excluding tax. The committed revision restates later credits to the original service date. Cancellation counts use the order date. Fulfilled, fully refunded tickets retain quantity and COGS. Catering recognition uses billed lines only, including distinct bills for a delivered event. Quotes never contribute. Product reach is non-additive. Status and product filters cannot allocate period expenses.

Separate SQL groups use serving allocation numerators by yield for K07. An explicit actual line basis is exclusive. Expenses by occurrence are net of reversals. Loss fractions and classified lot shrinkage enter K10 once. Event-linked expense is a component of K33. Common charges are visible without segment allocation. The Python layer combines exact fractions and calculates aggregate margins before final decimal serialization. No claim of statutory net income. Operational writes, complete lifecycle validation and waste reporting remain in Phase 07.

## Independent financial evidence

**Simulated scenario CSV controls, reconciled against the persisted API by the successful Windows resume. These are INR simulation results and do not represent Chinar finances.** The [independent calculator](../scripts/analytics_reference.py) reads verified CSVs outside the application. It extends quantity by price and checks gross less discounts against tax-exclusive headers. It uses original serving and production quantities, lot postings for raw losses and adjustments, batch yield for discards and date-based expenses. It never calls application KPI functions. Table values use INR unless indicated, with fractional values shown to six decimals.

| Measure | B-small, 1–28 Jan 2024 | B-full, 2024–25 |
|---|---:|---:|
| Gross | 227,185.00 | 35,407,660.00 |
| Discounts | 14,898.25 | 1,395,805.75 |
| Posted refunds | 1,320.87 | 335,950.69 |
| Net revenue | 210,965.88 | 33,675,903.56 |
| Restaurant revenue | 96,382.38 | 24,708,006.56 |
| Catering revenue | 114,583.50 | 8,967,897.00 |
| Completed tickets | 278 | 64,509 |
| Restaurant / catering bills | 273 / 5 | 64,177 / 332 |
| Cancelled tickets | 12 | 1,759 |
| Fulfilled portions | 2,004 | 274,932 |
| Average ticket | 758.870072 | 522.034190 |
| Served food COGS | 70,742.825435 | 11,158,790.274437 |
| Gross profit | 140,223.054565 | 22,517,113.285563 |
| Gross margin | 66.467172% | 66.864170% |
| Food cost rate | 33.532828% | 33.135830% |
| Incurred expenses | 91,561.00 | 8,078,994.00 |
| Raw and prepared loss input | 22,939.736855 | 1,055,369.994883 |
| Shrinkage | 21.688650 | 1,638.626860 |
| Operating profit | 25,700.629060 | 13,381,110.663820 |
| Operating margin | 12.182363% | 39.734971% |

Gross, discounts, refunds, net, expenses and shrinkage agree with prior ETL controls after unit conversion. Exact additive source sums reconciled for both profiles by outlet (1 and 3), day (28 and 731), month (1 and 24), segment (2 each), dish (64 each) and category (8 each). Product groups exclude ticket totals and all dimensions without full charge attribution exclude operating figures. On 1 January 2024 B-small had one completed order with INR 335 net, 103.85 served cost and an operating loss of 2,665.69 after expenses, losses and shrinkage. This demonstrates why gross and operating results must stay separate.

A1 previously persisted 575,507 receipts and 548,329 item observations. Its 501,163 quarantines, unresolved references, possible repeats, missing item rows, subtotal differences, unknown currency and uncertain costs prohibit financial interpretation. A2 historically had 760 dates, five missing dates, 5,320 product-days and 56 observed zero values. The host check repeats those assertions on the selected releases. No synthetic filling, revenue, transaction or profit claim for A2.

## Commands and results

Windows AMD64, Python 3.12.10, FastAPI 0.141.1, Pydantic 2.13.4, SQLAlchemy 2.0.45, Psycopg 3.3.2, Alembic 1.17.2, Ruff 0.14.10, Node 24.18.0, npm 11.16.0 and Next.js 16.3.4. Run Python from the project virtual environment. Backend commands run from backend unless specified.

| Verification | Observed outcome |
|---|---|
| python -m pip check and python -m ruff check . ../scripts | Passed. No broken dependencies or lint violations. |
| python -m alembic heads and python -m alembic upgrade head --sql | 0002_observations, offline SQL generated. No schema or index edits. Host subsequently confirmed drift and round trip checks. |
| python -m pytest -q --collect-only | 216 collected after adding the shared server regression, including 42 analytics cases. |
| python -m pytest -q -m "not integration" --tb=short | Exit 0, 167 passed in 41.20 s including 40 new analytics tests. 48 deselected. |
| python -m pytest -q tests/test_etl_db.py::test_public_fixture_validation --tb=short | Exit 0, one additional adapter fixture passed in 5.21 s. No database needed. |
| python -m pytest -q --capture=tee-sys --tb=short -x -k "not integration or test_public_fixture_validation" | After the logging fix, exit 0 with 169 passes in 22.54 s and 47 deselected. Includes the earlier local subset and the new regression. No skipped test counted. One existing Starlette TestClient HTTPX deprecation warning. |
| Development factory OpenAPI | Version 0.6.0, 47 paths and 89 component schemas. Checked authentication and error contracts. |
| SQLAlchemy PostgreSQL dialect inspection | 57 statement compilations across selected filters and dimensions with all required bind names present. Subsequent host execution covered the measured cases below. |
| Loopback Uvicorn and HTTPX | Health 200, missing required dates 422 and invalid credential 401. Successful financial report serialization also exercised with isolated test doubles. The later resume also exercised authenticated reports. |
| npm.cmd --prefix frontend run lint, typecheck, test and build | Each exited 0. Six Vitest tests passed. Production build succeeded. No frontend edits. |
| docker compose config --quiet and Windows PowerShell 5.1 parser | Configuration and syntax passed. The host confirmed a healthy PostgreSQL 17.12 container. Chrome passed on the host. |
| python -m scripts.verify_analytics --help from root with root and backend on PYTHONPATH | Loaded successfully. Benchmark results follow below. |

The [integration cases](../backend/tests/test_analytics_db.py) require a real disposable PostgreSQL 17 database. They test import changing an uncommitted scope to a measured one while preserving unrelated A2 observations, concurrent A1/A2/B requests, revision and scope rejection, equal prices, split servings, late and multiple credits, missing costs and billed catering. A read-only SQL fixture supplies states absent from immutable imports. No editing of a committed reference release. CI now requires the two cases to run without skips in addition to the existing checks.

### Windows regression and correction

The first host run with -Full -InitializeMissing confirmed Compose health on 5433, pip check, CI Ruff and Alembic head 0002_observations. Pytest stopped with 44 passed and one failed in 12.66 s. The collected order places both disposable analytics tests before the failing 503 sanitization test. The host transcript shows the expected sanitized 503 event on stderr, but pytest could not find it in caplog. The script exited 1 before development initialization, browser checks or benchmarks.

The shared in-process Uvicorn helper installed logging handlers and disabled propagation to pytest. A live health request followed by a TestClient request reproduced the missing log, as did both existing 503 and 500 sanitization cases in that order. The helper now leaves the logging configuration to pytest and temporarily suppresses only the access logger. That helper correction preserved production logging and assertions. The later diagnostic change raises 503 events to warning level.

From backend, python -m pytest -q --capture=tee-sys --tb=short tests/test_resources.py::test_live_server_preserves_log_capture tests/test_api.py::test_failure_is_sanitized failed all three cases before the fix and passed all three in 3.83 s afterwards. These passes are included in the 169 above. CI Ruff also passed. The subsequent Windows run passed all 216 cases before the new diagnostics.

### Performance and reproduction

The supplied Windows PowerShell 5.1 transcript dated 19 December 2026 ends with “Analytics verification completed successfully.” The user ran -Resume against PostgreSQL 17.12 with existing revision-1 receipts. No imports or full regression rerun were needed. The earlier workspace timeout and the original 503 are separate events. The original release and SQLSTATE are unknown. Sequential checks can warm caches before concurrent work, so this pass does not establish cold-start reliability or prove a causal fix.

| Release | Sequential overview ms | Concurrent overview ms, two workers |
|---|---:|---:|
| B-small | 144.4 | 141.4, 107.3 |
| A1 | 963.9 | 1100.9, 876.1 |
| A2 | 99.0 | 43.7, 75.7 |
| B-full | 1081.4 | 949.2, 845.4 |

All 12 returned HTTP 200 with the expected dataset and revision. The [verifier](../scripts/verify_analytics.py) matched independent CSV controls against persisted HTTP results for both simulations, including K03, K07, K08 and K10 in the financial table above. Daily and monthly series, segment, outlet, dish, category, expense totals and adjacent-day insights passed their assertions. Five completed tickets per simulation matched their line gross, discount and tax sums. A1 reconciled 575,507 receipt and 548,329 accepted item observations with 501,163 quarantines. A2 returned 5,320 observations across 760 dates with 56 recorded zeros and five missing dates. Both public profitability requests returned 422.

Each case had one warm-up and five measured HTTP 200 responses. Catalogue includes all four releases. Other cases use simulated B-full revision 1, 1 January 2024 through 31 December 2025 where applicable. Orders and comparison use the last 14 days. Orders, history and movements use limit 50. Menu ranks ten dishes by revenue, category ranks by gross profit and peaks group by hour. Rows and bytes are from the final response.

| Case | Rows / bytes | HTTP samples in ms | Median ms | Plans | SQL planning / execution ms | Shared hits / reads | Temp reads / writes |
|---|---:|---|---:|---:|---:|---:|---:|
| catalogue | 4 / 4441 | 96.476, 57.428, 46.954, 48.492, 46.07 | 48.492 | 0 | — | — | — |
| orders | 50 / 17625 | 21.7, 21.702, 21.388, 21.08, 23.034 | 21.7 | 0 | — | — | — |
| history | 1 / 1461 | 14.773, 15.524, 14.952, 14.732, 14.926 | 14.926 | 0 | — | — | — |
| movements | 50 / 9929 | 15.202, 15.207, 16.139, 17.682, 15.27 | 15.27 | 0 | — | — | — |
| summary | 1 / 8879 | 668.597, 658.589, 1463.749, 1397.446, 1364.206 | 1364.206 | 14 | 3.978 / 756.121 | 24242 / 46224 | 2004 / 2009 |
| monthly | 24 / 84484 | 668.129, 677.585, 720.429, 664.094, 717.116 | 677.585 | 7 | 2.191 / 836.938 | 24990 / 21204 | 2305 / 2310 |
| outlets | 3 / 12995 | 667.958, 745.693, 950.467, 908.376, 729.6 | 745.693 | 7 | 4.396 / 787.918 | 93397 / 33807 | 2306 / 2311 |
| menu | 10 / 30869 | 736.178, 709.244, 726.308, 942.182, 784.355 | 736.178 | 3 | 1.308 / 658.897 | 15610 / 0 | 2306 / 2311 |
| category | 8 / 25189 | 683.456, 668.761, 714.614, 732.753, 719.474 | 714.614 | 3 | 2.097 / 724.646 | 15610 / 0 | 2305 / 2310 |
| profit | 1 / 5034 | 580.656, 632.082, 589.586, 588.179, 578.601 | 588.179 | 7 | 1.830 / 681.810 | 26496 / 19682 | 2005 / 2010 |
| comparison | 1 / 8630 | 286.119, 272.529, 229.75, 214.46, 262.882 | 262.882 | 14 | 4.507 / 293.062 | 81442 / 37156 | 0 / 0 |
| peaks | 11 / 38922 | 736.458, 783.361, 691.957, 717.204, 717.879 | 717.879 | 4 | 1.647 / 764.538 | 17258 / 0 | 2305 / 2310 |

SQL columns sum the separate EXPLAIN ANALYZE replays of captured grouped statements per case, using root buffer counters in blocks. Zero captured plans indicates the verifier did not replay that case. These totals exclude other request work and cannot be subtracted from HTTP medians. Temporary block activity warrants monitoring. The sample size does not establish throughput, percentiles or a reason to change database settings. The full overview median was 1,364.206 ms. Monitor this endpoint and the observed temporary disk activity. The existing Starlette TestClient/httpx deprecation warning remains non-blocking.

With the existing PostgreSQL container running, use the [Windows resume procedure](TESTING.md#analytics-verification) from the project root.

~~~powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\verify_analytics.ps1 -Resume
if ($LASTEXITCODE -ne 0) { throw 'Analytics verification failed' }
~~~

## Phase 12 follow-up

Under N03, N06, N07 and N08, repeat cold and warm overview requests across all four releases, verify isolation during sustained concurrent representative workloads, and measure error rates, latency distributions, throughput, memory, database resource use and temporary block activity. Agree representative workloads and acceptance thresholds before measurement. Correlate any 503 with sanitized request ID, release, query category and SQLSTATE or pool timeout. Exercise recovery and restart, and inspect dependency compatibility for the existing Starlette warning. Investigate recurrent failures using observed evidence. Document results and unresolved reliability risks before the independent audit and deployment gate. This is deferred production-oriented verification. No change to query logic, timeouts, pool sizing or PostgreSQL configuration is warranted by the earlier non-reproducible failure alone.

## Acceptance checklist

Local means the indicated evidence exists without a live database dependency. Host includes the earlier disposable PostgreSQL suite and the later persistent resume as identified above. No mandatory criterion was removed. The user accepted the scope and known limitations. Checks 37 and 38 establish initial local performance evidence only. Check 32 covers the measured isolation probes, not sustained-load reliability. Check 43 records local CI coverage only. Check 46 leaves the staged review and publication to the user.

| # | Check | Requirement | Status and evidence |
|---:|---|---|---|
| 1 | KPI audit | A01–A03 B01–B06 G01–G05 | Local, contract and mappings reviewed |
| 2 | Implementation matrix | G01–G05 N05 | Local, shared rules and per-KPI rows |
| 3 | Development initialization | I06–I08 N06 | Host, four revision-1 receipts and canonical counts |
| 4 | Service architecture | N04 N09 | Local, scoped SQL and shared calculations |
| 5 | Shared filters | A02 | Host, Disposable membership checks and invalid filter tests |
| 6 | Precision | N05 | Local, rational allocation and Decimal serialization tests |
| 7 | Gross | G01 | Host, Both gross controls reconciled |
| 8 | Net | G01 B05 | Host, Both net controls reconciled |
| 9 | Orders and AOV | G02 | Host, Ticket counts and averages matched |
| 10 | Executive endpoint | A01 | Host, 12 successful scope probes and B controls |
| 11 | Trends | B01 | Host, Daily and monthly controls passed |
| 12 | Comparisons | A03 B04 | Host, Adjacent-day insights and prior controls passed |
| 13 | Undefined results | B04 N05 | Local, zero and missing history tests |
| 14 | Outlets | A02 G04 | Host, Outlet totals matched |
| 15 | Menu | B02 G05 | Host, Dish controls and ranking tests passed |
| 16 | Category | B02 G05 | Host, Category controls matched |
| 17 | Segment | B03 | Host, Segment controls matched |
| 18 | Catering duplication | B03 D02 | Host, Multiple-bill fixture and segment totals passed |
| 19 | Discounts | B05 | Host, Line and ticket discounts reconciled |
| 20 | Refunds | B05 | Host, Posted credits reconciled and split-credit fixture passed |
| 21 | Price history | G01 | Host, Immutable line prices and ticket checks passed |
| 22 | Cost history | G03 | Host, Serving and actual cost fixture passed |
| 23 | COGS | G03 | Host, Both yield-based controls matched |
| 24 | Gross results | G03 | Host, Gross profit and margin controls matched |
| 25 | Expenses | G04 | Host, Expense groups reconciled to K33 |
| 26 | Operating result | G04 | Host, K10 matched including losses and adjustments |
| 27 | Unsupported allocation | G04 N05 | Local, unavailable split tests |
| 28 | Historical patterns | B06 | Host, Hourly benchmark and tied peak tests passed |
| 29 | Capabilities | I08 N02 | Host, Public profitability rejected for both releases |
| 30 | No invented values | N04 N05 | Local, missing cost, currency and ratio tests |
| 31 | Public limitations | I01 N02 | Host, A1 quarantine and A2 missing dates verified |
| 32 | Authorization and isolation | N03 N07 | Host, Disposable RLS checks and all 12 persistent probes passed on resume |
| 33 | SQL grain | G01–G03 | Host, split-allocation SQL fixture passed |
| 34 | Independent reconciliation | G01–G05 | Host, Both simulated releases reconciled against CSV controls |
| 35 | Cross-endpoint agreement | A01 B01–B04 | Host, Series, groups, insights and sampled tickets passed |
| 36 | Dynamic behavior | I08 N04 | Host, disposable promotion and unrelated scope test passed |
| 37 | Full PostgreSQL plans | N08 | Host, 59 grouped plans across eight cases |
| 38 | Full HTTP measurements | N08 | Host, 60 measured responses across 12 cases |
| 39 | API schemas | N09 | Local, OpenAPI and isolated HTTP checks |
| 40 | Analytics tests | N08 | Host, 42 analytics cases within 216 passes. New diagnostic regression passed locally. |
| 41 | Regression suite | N08 | Host, database and Chrome passed before diagnostic changes |
| 42 | Live HTTP | N08 | Host, Authenticated Windows resume completed |
| 43 | CI coverage | N08 | Local workflow updated, hosted result separate |
| 44 | Windows procedure | N06 | Host, Initialization and separate resume completed |
| 45 | Documentation | N01 N09 | Local, linked matrix and traceability updated |
| 46 | Publication boundaries | N07 | Local working review, staged review remains separate |
| 47 | Phase boundary | N01 | Local, no later functionality |

## Change review and handoff

The 27 intended paths include 13 modifications and 14 additions.

Both git diff --check and git diff --cached --check exited 0 with an empty index and informational CRLF normalization warnings. The content review covered all 27 paths, including untracked files. No trailing whitespace or matches for the checked private-key, token, literal secret or credential URL patterns. Verified 228 relative file and directory links across README, AGENTS and docs, and checklist sequence 1 through 47. Ignore checks covered environment files, both generated profiles, both raw source roots, uploads, logs, database dumps and build output.

- Modified .github/workflows/ci.yml, README.md, backend/app/main.py and backend/tests/test_resources.py.
- Added backend/app/analytics with __init__.py, metrics.py, periods.py, queries.py, router.py, schemas.py and service.py.
- Added backend/tests/test_analytics.py and backend/tests/test_analytics_db.py.
- Added scripts/analytics_reference.py, scripts/verify_analytics.py and scripts/verify_analytics.ps1.
- Added docs/ANALYTICS.md and docs/PHASE_06_REPORT.md.
- Updated API_SPEC, ARCHITECTURE, DATASET_STRATEGY, DECISIONS, KPI_DEFINITIONS, PHASE_STATUS, SECURITY_AND_PRIVACY, TESTING and TRACEABILITY in docs.

Final publication preparation on 19 December 2026 reviewed all 27 files and confirmed 14 rounded financial values, 12 HTTP medians computed from 60 recorded samples, 59 SQL plans, 47 criteria and 228 relative links. Twenty representative ignored-path checks passed. The exact CI Ruff command from backend (python -m ruff check . ../scripts) and both Git whitespace checks exited 0. The index remained empty. Only documentation changed during final preparation, so no regression, migration, import, generation, reconciliation, benchmark or browser rerun was needed. The reviewed HEAD and cached origin/main both equal the base above. Live remote verification remains for the manual script. The earlier 216-case full suite predates the diagnostic regression, and the overlapping 86-case and 170-case local results are not added to it or presented as another full suite.

No dependencies, migrations, frontend, raw files, generated releases, environment files or unsanitized plans belong in this set. Read-only Git inspection only. Proposed subject **Add sales and profitability analytics**. The user approved manual publication after the successful host verification. Local and live remote hashes must match the reviewed base before staging, and the user must inspect the staged changes and confirm the commit. Publication and remote CI remain pending. No deployment, detailed operations, models, Power BI or dashboard work. The post-Phase 12 independent audit remains mandatory.

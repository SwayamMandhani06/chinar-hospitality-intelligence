# Phase 05 backend APIs and business logic

**Technical PASS - targeted public-source live verification satisfied. Manual publication approved and pending execution.** The user's conditional publication approval is satisfied by the supplied Windows host transcript. All 38 original criteria are retained and classified below. The clean starting main commit 46b31a12b8fef8c8477a16113b4143d06fc0b79d matches [Foundation checks 7](https://github.com/SwayamMandhani06/chinar-hospitality-intelligence/actions/runs/50355509981). The shell could not resolve GitHub. The prior run was verified in the browser. No new remote CI result or staging. Proposed subject **Add backend APIs and import services**.

## Scope and evidence

[Architecture](ARCHITECTURE.md), [endpoint and schema matrix](API_SPEC.md), [operator access](SECURITY_AND_PRIVACY.md), [preview and recovery](ETL.md), [requirement IDs](TRACEABILITY.md) and [Windows procedure](TESTING.md#api-verification) form the implementation record. The user approved Phase 05 only. Read-only operational inspection is distinct from the later analytical views. Direct edits to immutable releases are excluded. No migration changes, new infrastructure, analytics, training, frontend changes or deployment.

The supplied Windows PowerShell 5.1 transcript resolves the earlier Docker pipe denial and application connection failure for verification. The development public schema was empty with no migrations, registry, batches or business data. No initialization was requested. The optional development import modes have been reviewed but were not executed. Test data is disposable. Prior full-scale measurements remain [Phase 04 evidence](PHASE_04_REPORT.md).

Windows AMD64 Python 3.12.10, FastAPI 0.141.1, SQLAlchemy 2.0.45, Psycopg 3.3.2 and PostgreSQL 17.12. From the repository root run the consolidated [verification script](../scripts/verify_api.ps1) using the exact [commands](TESTING.md#api-verification). The following checks succeeded.

- docker compose config --quiet, project postgres up -d --wait and ps, python -m pip check, and from backend python -m ruff check . ../scripts and python -m alembic heads exited 0. One head 0002_observations. Offline upgrade SQL also exited 0. Disposable fresh upgrade, downgrade, re-upgrade and both Alembic comparisons passed.
- From backend, python -m pytest -q --capture=tee-sys --tb=short -x exited 0 with 171 passes in 54.48 s, no skips or failures and one existing Starlette HTTPX deprecation warning. These include 141 existing tests and 30 new tests. The separate restricted run with -m "not integration" passed 127 with 44 deselected. Do not sum the runs. Initial missing metadata defaults and formatting errors were corrected before reruns. The invalid CLI choice and retry messages came from negative tests.
- npm.cmd --prefix frontend run lint, typecheck, test and build each exited 0. Six Vitest tests passed. python scripts/check_stack.py --launch --verify-only exited 0 with one live Chrome pass in 3.1 s. Health and readiness returned 200. Both Git whitespace checks exited 0. CRLF normalization warnings are informational.
- python -m scripts.etl inspect succeeded separately for all four installed releases. No full reimport. The new live test generates B-small and registers empty A2 in a disposable database. It checks authorization, revision before and after confirmation, original receipt on replay, concurrent separation, history, issue access, filters and all 28 simulated record paths. CI now requires this test to appear without a skip in pytest JUnit output.
- Separate TestClient checks used a substituted database session for the six public collection combinations, checked unknown currency, denied sales reads and retained a zero observation. Actual A2 file preview read 760 rows and mapped 5,320 daily observations, seven dishes and one outlet. Public data was not promoted over HTTP in this run. A1 has ambiguous monetary units, incomplete lines, possible repeated items and unresolved references. Its 501,163 prior quarantines are source records, not issue occurrences. A2 gaps remain absent and supplied weather and outcome features are excluded.

## API measurements

Windows loopback Uvicorn and HTTPX, one request per row, all HTTP 200. The catalogue contains B-small and an empty A2 registration. All other measurements use B-small. SQL time sums client cursor executions and includes round trips. HTTP time includes authorization, database access and serialization. The high fixed call count includes role and row-policy checks. No per-record queries were added. These samples establish neither production capacity nor full-scale API latency.

| Resource and filters | Page | Rows | HTTP ms | SQL calls | SQL ms |
|---|---|---:|---:|---:|---:|
| datasets  | catalogue | 2 | 64.086 | 27 | 37.496 |
| imports  | limit=50 | 2 | 38.196 | 14 | 20.016 |
| dish  | limit=50 | 50 | 34.910 | 14 | 17.506 |
| event  | limit=50 | 5 | 39.481 | 14 | 23.540 |
| movement  | limit=50 | 50 | 41.439 | 14 | 22.484 |
| sales-order id | limit=50 | 1 | 77.580 | 14 | 47.881 |
| sales-order customer_id | limit=50 | 1 | 70.558 | 14 | 43.154 |
| sales-order end, outlet_id, start | limit=50 | 50 | 30.483 | 14 | 14.629 |

The initial restricted loopback smoke check measured health 200 in 103.4 ms, OpenAPI 200 in 1,282 ms and unauthenticated catalogue 401 in 8.5 ms. These single cold requests are separate from the host measurements.

## Working tree

21 intended files, including this report. The additional path is backend/tests/test_etl_db.py, which reuses the prior fictional public-adapter fixtures and adds two targeted cases. No credentials, raw records, generated datasets, temporary payloads or dependency directories belong in publication. The user controls staging and the staged review. No independent audit was conducted. The post-Phase 12 audit remains mandatory.

- .github/workflows/ci.yml
- README.md
- backend/app/config.py
- backend/app/main.py
- backend/tests/test_api.py
- backend/tests/test_etl_db.py
- docs/API_SPEC.md
- docs/ARCHITECTURE.md
- docs/DECISIONS.md
- docs/ETL.md
- docs/PHASE_STATUS.md
- docs/SECURITY_AND_PRIVACY.md
- docs/TESTING.md
- docs/TRACEABILITY.md
- backend/app/access.py
- backend/app/imports.py
- backend/app/resources.py
- backend/tests/test_resources.py
- scripts/api_data.py
- scripts/verify_api.ps1
- docs/PHASE_05_REPORT.md

## Acceptance checklist

Verified means supported for the approved slice by the prior host transcript, current checks or direct inspection. All applicable technical criteria are verified for the approved slices. Any remaining execution outside the scope is explicitly deferred. Later-phase work and actual initialization are explicitly deferred. Staged review and remote CI are separate publication gates.

| No. | Criterion | Classification and evidence |
|---|---|---|
| 1 | Existing API requirements and implementation are reviewed. | Verified for approved scope - Scope, roadmap and contracts |
| 2 | Backend router and service architecture is implemented. | Verified for approved scope - Router and projection inventory |
| 3 | Request and response schemas are validated. | Verified for approved scope - Pydantic and HTTP checks |
| 4 | API versioning and endpoint contracts are consistent. | Verified for approved scope - 40 OpenAPI paths |
| 5 | Dataset discovery and metadata endpoints work. | Verified for approved scope - Two registrations |
| 6 | Dataset capability restrictions are represented accurately. | Verified for approved scope - Four release contracts |
| 7 | Dataset context is safely established and released. | Verified for approved scope - Scoped transactions |
| 8 | Cross-dataset API access is rejected. | Verified for approved scope - Concurrent isolation and denied lookup |
| 9 | Approved authorization boundaries are implemented. | Verified for approved scope - Operator checks |
| 10 | Business reference endpoints work. | Verified for approved scope - B-small reference reads |
| 11 | Approved sales operational endpoints work. | Verified for approved scope - Orders, lines and refunds |
| 12 | Approved inventory and procurement endpoints work. | Verified for approved scope - Purchases, lots and ledger |
| 13 | Approved catering and waste endpoints work. | Verified for approved scope - Events, reservations and losses |
| 14 | Approved customer and financial endpoints work. | Verified for approved scope - Pseudonyms and expense facts |
| 15 | Historical demand observation access works where required. | Verified for approved scope - A2 live persisted demand records, zero servings and missing calendar date |
| 16 | Filtering, sorting and pagination work. | Verified for approved scope - Bound cursor and filter tests |
| 17 | Monetary and quantity precision are preserved. | Verified for approved scope - Decimal serialization |
| 18 | Unknown and unsupported values are represented correctly. | Verified for approved scope - Live A1 unknown currency and prohibited KPIs; live A2 zeros and unsupported reads |
| 19 | Approved operational write services enforce business rules. | Verified for approved scope - Authorized A2 commit and rollback; direct edits belong to Phase 07 |
| 20 | Existing ETL services are reused. | Verified for approved scope - Shared ETL pipeline |
| 21 | Secure file upload validation works. | Verified for approved scope - Upload limits and unsafe input tests |
| 22 | Import preview works without canonical data mutation. | Verified for approved scope - Live A2 preview and fingerprint checks preserve revision zero |
| 23 | Import execution and lifecycle handling work. | Verified for approved scope - Live A2 failed and successful attempts, A1 CLI-only boundary |
| 24 | Import history and rejection summaries work. | Verified for approved scope - Live batch history, file digests, actors and A1 quarantine issue codes |
| 25 | Import idempotency and transaction integrity are preserved. | Verified for approved scope - Live A2 rollback, retry and replay; A1 replay and isolation |
| 26 | Error responses are consistent and sanitized. | Verified for approved scope - Safe error tests |
| 27 | Structured logging is appropriate. | Verified for approved scope - Structured request and audit review |
| 28 | Representative API performance is measured. | Verified for approved scope - Eight timed requests |
| 29 | OpenAPI documentation matches implemented endpoints. | Verified for approved scope - Development schema and security checks |
| 30 | Development data initialization is safe and documented. | Verified inspection and CLI syntax; actual initialization deferred by user - Read-only inspection and documented opt-in |
| 31 | New API tests pass. | Verified for approved scope - 30 earlier API tests passed and the added live API case passed |
| 32 | Existing regression tests pass. | Verified for approved scope - 171 earlier backend and six frontend passed; three targeted host tests passed, including both new cases and modified public persistence case |
| 33 | Live HTTP integration tests pass. | Verified for approved scope - Live Uvicorn, PostgreSQL and Chrome; A2 public HTTP promotion and A1 CLI-to-HTTP reads passed |
| 34 | CI includes appropriate API verification. | Verified workflow configuration; remote execution deferred until publication - JUnit workflow guard, remote run pending |
| 35 | Windows verification instructions are reproducible. | Verified for approved scope - Both Windows procedures passed; PublicCheck returned success in 9.02 s |
| 36 | Documentation and requirement traceability are updated. | Verified for approved scope - Report and ID mapping |
| 37 | Restricted or sensitive data is excluded from publication. | Verified working-tree review; staged review deferred - Working tree and ignore review, staged review pending |
| 38 | No later-phase analytics, forecasting or dashboard implementation has started. | Verified for approved scope - Scope review |

## Targeted finalization evidence

A1 is deliberately CLI-only for preview/promotion. The Phase 05 roadmap requires HTTP preview and commit for the supported workflow; I03-I07 require validated intake, preview, issues, replay and atomic promotion. The existing ETL HTTP contract and local API decision assign A1 and B-full to CLI and B-small and A2 to the bounded HTTP adapter. A1 HTTP promotion is not applicable; A1 CLI ingestion and scoped HTTP history/observations are applicable. A2 pinned CSV promotion is applicable over HTTP. The demand workbook/CSV template stays preview-only. No production pins, constraints or routes changed.

The new test reuses the Phase 04 synthetic A1/A2 fixture factory (temporary test-only manifests, evidence and pins, explicit fictional names and provenance). A2 uses the actual semicolon format. It exercises real Uvicorn HTTP and disposable PostgreSQL. A1 is tested through the CLI's shared pipeline service and HTTP reads, with quarantined rows and issue codes; HTTP upload/commit must be rejected. A2 tests denied authentication, wrong fingerprint, unchanged revision after preview, installed file tampering, rollback after otherwise successful reconciliation, audited failed state, valid retry, metadata and digest equality, zero observations, missing calendar date, replay and isolation. The separate fixture validation case runs actual file checks/adapters without a database. The first isolated test invocation exposed a late import of test helpers after the temporary pin override; moved the import to collection time and reran.

Current restricted Windows results: exact CI Ruff command passed. Targeted API/ETL/service tests (not integration) passed 79, one deselected, in 8.91 s. The new fixture-only test passed in 3.09 s. These targeted results overlap the previous suite except the added fixture case. Collection now finds 173 backend tests (171 previous plus two new, including one additional live API test); 173 is a collection count, not a pass count. The last complete backend suite is 171 passed and frontend suite six passed. The Starlette HTTPX deprecation warning remains non-blocking. OpenAPI inspection counted 40 distinct path entries and 40 method/path operations. No schema changes. The live test could not provision the disposable database because psycopg reported ConnectionTimeout. Docker Compose ps also reported denied access to the Docker engine. The subsequent [PublicCheck](TESTING.md#public-source-finalization) host run resolved this verification blocker. The CI workflow now requires both live HTTP cases to execute.

The development inspection supplied earlier reported an empty public schema. Initialization is intentionally not executed here. The reviewed initializer checks the exact development target, migration head, source fingerprints, registry identity and persisted counts; it preserves prior imports and validates replay. See [initialization commands](TESTING.md#explicit-development-initialization). Actual owner provisioning/migration and selected imports remain future opt-in operations.

The full-scale PostgreSQL plans and execution measurements in [Phase 04](PHASE_04_REPORT.md) are database measurements only. The eight Phase 05 HTTP timings above use the small fixture. Before relevant Phase 06 verification, explicitly initialize the chosen data; benchmark representative authenticated HTTP catalogue, filtered order/observation, history and movement pages on the full persisted dataset, recording release/revision, filters, page size, rows, status, response time, repeat count and environment. Full-scale HTTP performance remains unverified.

Final content review checked all 21 changed paths, 128 relative documentation links, the 38 checklist rows, trailing whitespace and credential patterns. No matching private key, token, connection-string credential or hardcoded environment-secret patterns were found. Reviewed ignore boundaries for .env, raw/generated data, uploads, run output, dependencies and builds; no tracked files in the checked prohibited paths. No staged files. Both Git whitespace checks and the exact CI Ruff command passed. PowerShell script syntax parsed without errors. No schema paths changed.

### Successful Windows host finalization

The user supplied the successful Windows PowerShell transcript for `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\verify_api.ps1 -Mode PublicCheck`. The designated Compose PostgreSQL container was healthy, PostgreSQL 17.12 was reported by both disposable database tests, and the exact CI Ruff command passed. All three cases passed in 9.02 s with no failures or skips and one existing non-blocking Starlette HTTPX deprecation warning. Both Git whitespace checks passed with informational CRLF normalization warnings. The script printed Chinar API PublicCheck completed successfully.

- test_public_fixture_validation passed.
- test_isolated_public_observations passed.
- test_live_public_import_boundary passed. The transcript explicitly confirmed A1 CLI plus HTTP reads and A2 HTTP rollback, commit and replay. The fixture assertions cover authorization, fingerprints, rollback without canonical facts or a new revision, audit metadata, successful retry, original receipt replay, isolation, quarantines, zero demand and unsupported queries.

The two newly added cases passed and the existing modified public-persistence case passed. Across the prior 171-case complete backend run and the targeted three-case host rerun, all 173 distinct collected backend cases have passing evidence, including 31 API cases. No single 173-case full-suite run is claimed. Six frontend tests and the earlier Chrome verification remain unchanged. No full-scale imports or development initialization were executed during finalization.

All 38 Phase 05 technical acceptance criteria are satisfied for the approved scope, including the documented deferred initialization and publication-stage checks. The user controls manual publication. No staging, commit, push or Phase 06 work occurred. Remote synchronization and CI for the new commit remain unverified.

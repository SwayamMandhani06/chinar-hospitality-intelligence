# Verification and independent review plan

## Dashboard verification

Use normal Windows PowerShell 5.1 with the existing development environment, Docker Desktop running, a healthy existing Compose postgres service, Chrome and ports 8001 and 3001 free (orphaned workspace servers on those ports are cleanly stopped by `verify_dashboard.ps1` using `Get-NetTCPConnection`). Retain the installed pinned A1/A2 data, B-small/B-full/B-work releases, and the `B-chinar-513d6eeeaacf52` 1-year workspace. For ordinary development use, run `npm run dev` at the repo root instead of running verification scripts.

```powershell
Set-Location D:\Projects\chinar-hospitality-intelligence
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\verify_dashboard.ps1
if ($LASTEXITCODE -ne 0) { throw 'Dashboard checks failed. Review the first failure.' }
```

The script verifies Compose health, reuses database regression checks including disposable migrations (`0007_bi_reporting_views`), runs frontend lint/typecheck/Vitest/production build and `check_stack.py`, and executes both live Playwright suites via `scripts/verify_dashboard.py`. The persistent suite authenticates via an ephemeral administrator account (deactivated and session-revoked in `finally:`) against `B-chinar-513d6eeeaacf52` (`68` forecast runs + `1` segment run), verifies all 12 views (including **Reports** preview, multi-page PDF download, full-scope CSV export, and Power BI `.zip` package download), 6 responsive widths, dark theme, zero non-announcer alerts, and captures PNGs in `artifacts/dashboard`. The disposable suite tests persistent order and supplier writes (`revision 1 -> 3`), browser refresh persistence, updated `Reports` screen reconciliation, sign-out session clearing, and unauthenticated `401` denial in an isolated disposable database.

Before running `verify_dashboard.ps1` after pulling Phase 11, apply migration `0007_bi_reporting_views` to your existing `chinar_dev` database once using your existing `chinar_owner` credential (`scripts/api_data.py --upgrade`), then launch verification:

```powershell
.\.venv\Scripts\python.exe -m scripts.api_data --upgrade
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\verify_dashboard.ps1
```

Observed Phase 11 live Windows telemetry to carry forward into **Phase 12 performance investigation**:
- Initial persistent inventory reorder latency measured **`13.7 seconds`** (exceeding typical interactive targets; inspect index selectivity / CTE plans in Phase 12 without increasing timeouts).
- Initial cold KPI reconciliation execution measured **`~7 seconds`** (inspect SQL aggregation path in Phase 12).

For manual interactive exploration after building, create a local administrator (`.\.venv\Scripts\python.exe -m scripts.init_admin --username admin --email admin@chinarhospitality.local --display-name "Chinar Administrator"`) and run `npm run dev` cleanly on ports `8001`/`3001`, or launch `verify_dashboard.ps1 -Serve` and open [the Chinar workspace](http://127.0.0.1:3001/). Backend [health](http://127.0.0.1:8001/api/v1/health) and [readiness](http://127.0.0.1:8001/api/v1/ready) remain active; the client `/status` page is removed (`HTTP 404`). See [Phase 10 evidence](PHASE_10_REPORT.md).

The [matrix](TRACEABILITY.md) lists the obligation and the [roadmap](ROADMAP.md) identifies when each suite becomes applicable. See [phase status](PHASE_STATUS.md) for actual results.

## Approved foundation results

Windows verification passed with 21 backend tests, six frontend unit tests and three Chrome runs in one uninterrupted stack check. Automatic recovery took 5.8 seconds. The Starlette TestClient warning is non-blocking. [Foundation run 4](https://github.com/SwayamMandhani06/chinar-hospitality-intelligence/actions/runs/50283184313) passed on the formatting fix. In Phase 12, repeat setup on a fresh machine from a clean checkout and record installation and test results before the independent audit.

## Run the foundation checks

Complete [local setup](../README.md) first. Use PowerShell at the project root. Backend tests without the integration marker use isolated settings and deterministic doubles. The full suite requires the actual database, verifies PostgreSQL version 17, the selected database, the login and its privileges. It fails if these cannot be verified.

Use normal Windows PowerShell with Docker Desktop running and Chrome installed. Leave 8001 and 3001 free for temporary servers. Check for stale environment overrides by name only. If any are listed, review them against the local templates before continuing. Stop on any nonzero exit. Do not run the outage test against shared services.

~~~powershell
Set-Location D:\Projects\chinar-hospitality-intelligence
Get-ChildItem Env: | Where-Object Name -Match '^(DB_|POSTGRES_|COMPOSE_|NEXT_PUBLIC_|CORS_ORIGINS|APP_ENV)' | Select-Object Name
$py = '.\.venv\Scripts\python.exe'
docker compose -p chinar-intelligence -f compose.yaml config --quiet
docker compose -p chinar-intelligence -f compose.yaml up -d --wait postgres
docker compose -p chinar-intelligence -f compose.yaml ps postgres
& $py -m pip check
& $py -m ruff check backend scripts
& $py -m alembic -c backend\alembic.ini heads
& $py -m alembic -c backend\alembic.ini upgrade head --sql > $null
& $py -m pytest backend -q
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend run typecheck
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
$env:PLAYWRIGHT_CHANNEL = 'chrome'
& $py scripts\check_stack.py --launch
docker compose -p chinar-intelligence -f compose.yaml ps postgres
git status -sb
git diff --check
git diff --cached --check
git check-ignore .env frontend/.env.local tmp/wheels/example.whl .venv/Scripts/python.exe frontend/node_modules/example frontend/.next/BUILD_ID
~~~

Expect one head, 0002_observations, after 0001_hospitality. Offline SQL rendering does not connect. The full suite provisions an isolated database for migration tests. To isolate the unit suite use `& $py -m pytest backend -q -m "not integration"`. The integration test uses Settings and the application login on 127.0.0.1:5433, mapped to container port 5432. It checks readiness, the actual database, current role, server major version and administrative privileges.

The launch option starts the development API on 8001 and production UI on 3001, checks the OpenAPI title and paths, and closes its own child processes on exit. Omit the option if both Chinar servers already run. With bundled Chromium installed, omit the Chrome channel setting.

The checker first requires HTTP 200 for health and readiness and a successful Playwright pass. It targets only the postgres service in this checkout's compose.yaml under project chinar-intelligence. During the outage it expects health 200, readiness 503 and an unavailable database label. A finally block attempts to start the same container with a 90-second health wait even on test failure. The checker retries engine failures after 2, 5, 10 and 20 seconds, with a 120-second command timeout per attempt. Persistent failures exit with a recovery instruction. The final pass requires both endpoints and UI indicators to recover. A forced process exit or engine failure can interrupt cleanup. Restore with `docker compose -p chinar-intelligence -f compose.yaml start --wait postgres`. Once healthy, run `& $py scripts\check_stack.py --launch --verify-only` for a fresh healthy browser and HTTP pass without another outage. This does not prove that the original API process survived an engine interruption. The browser case also retries and checks mobile width. See the [CI workflow](../.github/workflows/ci.yml). A workflow file alone provides no CI result.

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

Codex leads development, testing and verification throughout the project. For every phase record date, revision, changed IDs, configuration digest, commands and working directories, process exit codes, passed/failed/skipped counts, evidence path, defect, fix, rerun and remaining risk in [phase status](PHASE_STATUS.md). Update matrix rows accordingly. Automated tests, acceptance checks, regression testing and documentation remain mandatory. Codex reviews every changed and new file read-only. After technical verification and approval the user performs staged review, commit and push under the [Git workflow](../AGENTS.md). Wait for publication, CI confirmation and separate phase approval.

## Independent audit

Antigravity may investigate complex issues earlier. Routine phase reviews do not require an independent audit. After Phase 12 integration and system testing, run a comprehensive independent Antigravity audit before Phase 13 deployment. Supply the tested revision, clean setup steps, data scopes, source hashes, expected invariants, traceability and test results. Review data isolation, financial reconciliation, time leakage, security, recovery and reporting parity. Record findings separately from Codex checks. Codex must fix blockers, rerun affected suites and document closure against the release revision. Reassess affected audit findings if that revision changes. Any mixed data, fabricated result, leakage, destructive replay or unexplained reconciliation difference blocks release.

## Dataset regression

From the repository root use the existing interpreter and run the [dataset procedure](../data/README.md). Backend pytest discovers offline tests automatically, with the repository root added only to its test import path. No public download or large generation runs in ordinary CI. Fixtures use fictional rows in temporary directories. Corruption cases recompute inventory metadata so that accounting failures cannot pass solely because a checksum changed.

~~~powershell
$py = (Resolve-Path .\.venv\Scripts\python.exe).Path
Push-Location backend
& $py -m ruff check . ../scripts
& $py -m pytest -q tests/test_datasets.py
& $py -m pytest -q -m "not integration"
& $py -m pytest -q
Pop-Location
~~~

The [Phase 02 run record](PHASE_02_REPORT.md) records the restricted-shell readiness failure and the successful Windows host rerun with all 62 tests and the healthy Chrome scenario passing.

## Database verification on Windows

Use a normal Windows PowerShell terminal with Docker Desktop running, the configured project environment and installed Chrome. Free ports 8001 and 3001 for temporary servers. Use the standard loopback Compose configuration and avoid shell overrides. The script stops on nonzero exit, does not induce an outage and leaves the project service running.

~~~powershell
Set-Location 'D:\Projects\chinar-hospitality-intelligence'
.\scripts\verify_database.ps1
~~~

The [complete procedure](../scripts/verify_database.ps1) validates Compose, starts only the project postgres service, shows its status, runs pip check, the CI lint command, Alembic heads and the full pytest suite with live output. It then runs frontend lint, types, tests, build, Chrome verify-only and read-only Git checks. Retain the PostgreSQL version, migration comparisons, plan, pytest summary, browser result and exit codes. Share only sanitized errors if a command fails.

The existing readiness test queries chinar_dev as chinar_app. The new fixture uses the existing local bootstrap credential only to create and clean up a randomly named chinar_test_ database and three temporary limited roles. A test owner creates tables in public. Application and reader tests connect with their own credentials. From an empty template, upgrade to head, run Alembic check, downgrade to base, verify only alembic_version remains, upgrade and check again. The downgrade guard requires the exact generated test name. Catalog assertions cover all model constraints, indexes and forced policies. Interrupted cleanup may leave a test database or roles. Investigate the exact run before cleanup. Never remove project volumes or run a development downgrade.

The [Phase 03 Windows evidence](PHASE_03_REPORT.md#successful-windows-host-verification) records exit 0 for the complete script, all 99 backend tests, both migration comparisons, six web tests, and the healthy browser scenario. The development schema was left untouched.

## Applying the schema separately

The host verification above does not require a persistent owner or change the development schema. For an authorized new development database, provision roles once from the project root. Check existing roles first. Stop if names collide. Keep the owner password private and separate. The interactive psql password prompt avoids putting it in command history.

~~~powershell
docker compose -p chinar-intelligence -f compose.yaml exec postgres psql -X -v ON_ERROR_STOP=1 -U postgres -d chinar_dev
~~~

~~~sql
CREATE ROLE chinar_owner LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
CREATE ROLE chinar_reader NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
GRANT CONNECT ON DATABASE chinar_dev TO chinar_owner;
GRANT CREATE ON SCHEMA public TO chinar_owner;
\password chinar_owner
\q
~~~

Run the following only when applying the approved migration. Use a separate PowerShell session and close it afterwards. Keep the API on the existing application login.

~~~powershell
$py = (Resolve-Path .\.venv\Scripts\python.exe).Path
$owner = Get-Credential -UserName chinar_owner -Message 'Migration login'
try {
    $env:CHINAR_OWNER_PASSWORD = $owner.GetNetworkCredential().Password
    & $py -m alembic -c backend\alembic.ini upgrade head
    if ($LASTEXITCODE -ne 0) { throw 'Upgrade failed' }
    & $py -m alembic -c backend\alembic.ini check
    if ($LASTEXITCODE -ne 0) { throw 'Schema comparison failed' }
} finally {
    Remove-Item Env:CHINAR_OWNER_PASSWORD -ErrorAction SilentlyContinue
}
~~~

No startup create_all, implicit import or automatic downgrade. The migration expects PostgreSQL 17's default public schema permissions. Do not run on shared or unrelated databases.

## Local ETL verification

Use [the consolidated procedure](ETL.md#verify-without-changing-development-data). The new [script](../scripts/verify_etl.ps1) installs the requirements overlay, checks Node and Python, checks the intended input roots, runs the complete Phase 03 regression script and then the isolated loader. A missing manifest stops verification. Routine CI installs the overlay, checks the CLI and runs the full pytest suite including synthetic A1 and A2, generated small B, concurrency, interrupted writes, quarantine, scope cleanup, replay and source tampering. Full datasets remain local.

For independent reproduction in an already configured environment with the database running, use these commands from the root.

~~~powershell
$py = (Resolve-Path .\.venv\Scripts\python.exe).Path
$previous = $env:PYTHONPATH
try {
    $env:PYTHONPATH = "$PWD;$PWD\backend"
    $result = 'data\profiles\etl-' + [guid]::NewGuid().ToString('N')
    & $py backend\tests\verify_imports.py --output $result --full
    if ($LASTEXITCODE -ne 0) { throw 'ETL verification failed' }
} finally {
    $env:PYTHONPATH = $previous
}
~~~

The [run report](PHASE_04_REPORT.md) records the successful Windows host verification separately from the earlier isolated Linux measurements. The Windows full run returned exit 0, with 141 backend tests and one non-blocking Starlette TestClient/httpx deprecation warning. All tests use temporary databases except the existing connectivity probe. The DDL owner runs ANALYZE for the full workload, then the restricted runtime obtains seven EXPLAIN ANALYZE plans with buffers. Query timings depend on data, hardware, cache state and concurrency.

## API verification

From Windows PowerShell 5.1 with Docker Desktop running, the project environment installed and ports 3001 and 8001 free, run the following.

~~~powershell
Set-Location D:\Projects\chinar-hospitality-intelligence
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\verify_api.ps1
if ($LASTEXITCODE -ne 0) { throw 'Verification failed' }
~~~

The [wrapper](../scripts/verify_api.ps1) calls verify_database.ps1 for Compose, pip, Ruff, Alembic, pytest, frontend and Chrome checks. The [live test](../backend/tests/test_resources.py) runs a temporary Uvicorn server on loopback, generates B-small and uses an empty second registration in a disposable database. It exercises HTTP preview, promotion, replay, concurrent dataset reads, pagination and status. CI checks the test appears in JUnit without a skip. No public download or full import is needed. The final development inspection uses a read-only bootstrap connection for schema state and the scoped application role for counts. An empty development schema is a valid verification outcome.

### Explicit development initialization

Run only on the local PostgreSQL 17 chinar_dev at 127.0.0.1 port 5433. Check existing roles first and follow [owner provisioning](#applying-the-schema-separately) for missing roles only. The application role needs TEMP. Prepare the selected source under the standard directory in [ETL](ETL.md). Choose one command. Small and Full are independent simulation releases. A1 and A2 each require their own selection.

~~~powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\verify_api.ps1 -Mode Small
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\verify_api.ps1 -Mode Full
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\verify_api.ps1 -Mode A1
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\verify_api.ps1 -Mode A2
~~~

Check the native exit code immediately. The [initializer](../scripts/api_data.py) verifies target and fingerprints, prompts privately for the existing owner password, upgrades pending migrations, checks drift, registers the selected release, then uses the restricted runtime importer. Exact replay preserves business rows and verifies persisted data again. Registration conflicts stop the command. No implicit replacement, downgrade, reset or deletion. Keep the resulting dataset ID and revision for later work. These modes change development state and are excluded from routine verification.

## Public-source finalization

From Windows PowerShell 5.1 with Docker Desktop running, execute from the project root.

~~~powershell
Set-Location D:\Projects\chinar-hospitality-intelligence
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\verify_api.ps1 -Mode PublicCheck
if ($LASTEXITCODE -ne 0) { throw 'Public-source checks failed' }
~~~

This mode starts only the designated PostgreSQL service, runs the exact CI Ruff command and three targeted cases (fixture validation, prior public persistence regression and live public HTTP boundary). Both database cases create disposable databases and clean them up. Require three passes and no skipped cases. No actual publisher data, development initialization or full-scale import is needed. CI also requires the live test to execute. The earlier complete suite had 171 backend and six frontend passes. The Windows host ran all three targeted cases successfully in 9.02 s with one non-blocking Starlette deprecation warning and no failures or skips. The earlier 171 backend cases plus the two newly added passing cases cover all 173 distinct collected cases; the modified existing case was also rerun. No single 173-test full-suite execution is claimed.

### Inspect, migrate and reconcile development data

Before selecting any initialization mode, inspect without writing. The following commands assume the intended chinar_dev target, existing dedicated roles and local environment.

~~~powershell
Set-Location D:\Projects\chinar-hospitality-intelligence
$py = (Resolve-Path .\.venv\Scripts\python.exe).Path
$env:PYTHONPATH = "$((Get-Location).Path);$((Get-Location).Path)\backend"
& $py -m scripts.api_data
if ($LASTEXITCODE -ne 0) { throw 'Development inspection failed' }
~~~

The report prints the schema revision, registry IDs, import batches, revisions, committed receipt and persisted counts where registered. Empty schema is a valid inspection result. For a schema-only upgrade use the exact owner-password and Alembic commands in [Applying the schema separately](#applying-the-schema-separately) after confirming the target and provisioning missing roles only. Alternatively each explicit initialization mode performs pending upgrade and drift check before import. Run one chosen mode from [Explicit development initialization](#explicit-development-initialization); check the exit code before the next. After importing, run scripts.api_data again. To independently compare persisted records and expose batch history for a selected release, for example B-small, use:

~~~powershell
& $py -m scripts.etl history B-small
if ($LASTEXITCODE -ne 0) { throw 'Import history failed' }
& $py -m scripts.etl reconcile B-small
if ($LASTEXITCODE -ne 0) { throw 'Reconciliation failed' }
~~~

Replace B-small only with the selected registered release (B-full, A1 or A2). Reconcile revalidates the chosen source and compares stored data, so full profiles require time and storage. It does not promote new facts. Do not run these larger imports for finalization. Full-scale HTTP measurements are a future verification requirement after explicit loading; Phase 04 SQL plans are not HTTP timings.

## Analytics verification

For the four existing revision-1 releases, use a running local PostgreSQL container and run from the project root.

~~~powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\verify_analytics.ps1 -Resume
if ($LASTEXITCODE -ne 0) { throw 'Analytics resume failed' }
~~~

Resume checks all four sources and existing receipts, skips the regression wrapper and rejects -InitializeMissing. It runs sequential and concurrent overviews before reconciliation and benchmarks. On failure retain only sanitized request events and probe results. Match request IDs to release, duration and failure code. Never share raw PostgreSQL logs, SQL, credentials or environment files.

### Initial verification

Run from the designated checkout with Docker Desktop, Chrome, the pinned Python and Node dependencies, all four local source directories, and ports 3001 and 8001 free.

~~~powershell
Set-Location D:\Projects\chinar-hospitality-intelligence
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\verify_analytics.ps1 -Full -InitializeMissing
if ($LASTEXITCODE -ne 0) { throw 'Analytics verification failed' }
~~~

Omit -Full for B-small. Omit -InitializeMissing to refuse initialization. On a fresh chinar_dev with neither role and no public tables, the opt-in creates the limited owner and reader from the [existing procedure](#applying-the-schema-separately). Set a dedicated new password at the private psql prompts and enter it again at the importer prompt. With existing roles keep the current owner password. Partial role setup stops for inspection. No password belongs in the command or shared output.

The opt-in uses scripts.api_data only for missing releases after checking the target and sources. No startup writes or development reset. The existing regression procedure runs disposable migrations, tests and Chrome. The additional verifier binds an ephemeral server, reconciles source data and HTTP groups, and records one warm-up and five HTTP samples per case plus separate EXPLAIN ANALYZE buffer evidence. The maximum of five is not a production percentile. Phase 12 must exercise sustained representative concurrent workloads, cold and warm requests, recovery and resource monitoring, particularly the full overview and temporary PostgreSQL disk activity. Use sanitized diagnostic correlation if the earlier unexplained 503 recurs. Review the non-blocking Starlette TestClient/httpx warning during dependency compatibility checks. Share sanitized output only. Keep the computer awake for full imports. A prior B-full Windows import took about 21 minutes. That historical measurement does not predict the duration of this run.

## Operational verification

Run in Windows PowerShell 5.1 at the project root. Start the existing healthy Chinar PostgreSQL service and leave ports 3001 and 8001 free. Use the existing .env, .venv, frontend dependencies, Chrome, the four original source directories and the committed reference database. The explicit setup flag prompts privately for the existing chinar_owner password after regressions and preflight. Do not paste credentials into chat or command history.

~~~powershell
Set-Location D:\Projects\chinar-hospitality-intelligence
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\verify_operations.ps1 -Full -InitializeWorkspace
if ($LASTEXITCODE -ne 0) { throw 'Phase 07 verification failed' }
~~~

This checks the target, Compose health, dependencies, exact CI Ruff, full pytest with disposable migration and operational tests, web checks, Chrome and Git whitespace. The preflight requires all four reference receipts at revision 1 and schema 0002 or 0003. Explicit initialization applies the forward migration and seeds only a missing B-work via the existing registration and import pipeline. A previous workspace is retained. No database reset, reference regeneration, reference import or container restart. Persistent verification uses authenticated loopback HTTP and scoped PostgreSQL reads. It checks both profiles independently, public restrictions, workspace presence, mixed concurrency, warm-up and five measurements per benchmark with grouped EXPLAIN ANALYZE plans.

The workspace inventory probe reports the estimated plan after a failure. On success it measures the scoped balance query with EXPLAIN ANALYZE under the same 10-second statement limit and requires one execution of the per_lot aggregate. At revision 1 the inventory items must match B-small.

Once initialized, omit -InitializeWorkspace for read-only development verification. Omit -Full for B-small sampling. Use -Full -SourceOnly for offline simulated CSV controls without host checks. Disposable tests generate only temporary small fixtures. Save the exit code, pass/fail/skip counts, summarized results, query evidence and any sanitized failure request IDs. Do not count source-only checks as a live pass. See [open evidence](PHASE_07_REPORT.md).

## Phase 07 follow-up verification

The final local run passed the Phase 07 scope. Phase 10 must measure inventory and reorder in actual dashboard journeys, check revision refresh, simulated-data labels, permissions, idempotent submission and stale and failure states. Phase 12 must cover representative sustained load with specified hardware, concurrent writes and reads, failure and recovery, isolation, resource observations and full reconciliation. Monitor inventory and reorder timing, temporary blocks and intermittent 503s. The 55 local HTTP measurements and 39 SQL plans are a baseline only. Revisit the existing Starlette warning during dependency review. Do not change capacity settings without measured need. Forecast revision invalidation is a Phase 08 and Phase 12 verification requirement; no model exists yet.

## Forecast verification

Run from Windows PowerShell 5.1 with the existing healthy PostgreSQL 17 container, Chrome, frontend dependencies, Python 3.12 virtual environment, pinned raw A2 source, existing generated B-full files for the full source cross-check and registered reference releases plus B-work. Free ports 3001 and 8001. The script does not stop other processes.

```powershell
Set-Location D:\Projects\chinar-hospitality-intelligence
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\verify_forecasting.ps1 -Install -Upgrade -Full
```

- Install requests binary wheels for the [pinned CPU stack](../backend/requirements-forecast.txt). Pip consistency and imports must succeed. The script checks Compose health and inspects the schema, runs the [existing verification](../scripts/verify_database.ps1) with disposable tests, frontend, Chrome and whitespace checks, then verifies the development releases.
- Upgrade permits forward Alembic migration on the existing chinar_dev only. Enter the existing limited chinar_owner password privately at its prompt if needed. The application does not migrate automatically. No resets, reimport or regeneration of development data. The disposable test creates a longer temporary simulation to exercise invalidation.
- Full adds B-full to A2. Verification writes derived records only. Rerun without Install or Upgrade after successful setup. Matching runs are reused. A nonzero exit blocks acceptance. Keep sanitized scope, run IDs, errors, timings, statuses, scores and test counts. Omit credentials and private rows.

For individual diagnostics after setup, use the following commands from the same directory. Train compares candidates, scores the held-out block after selection, refits, checks reproducibility, stores results and prints the evaluation summary. Use the [read API](API_SPEC.md#forecast-reads) to inspect a specific run, its origin, fold evidence and lifecycle.

```powershell
$env:PYTHONPATH = "$PWD;$PWD\backend"
$py = (Resolve-Path .\.venv\Scripts\python.exe).Path
& $py -m scripts.forecasting inspect
& $py -m scripts.forecast_reference
& $py -m scripts.forecasting profile --release A2 --outlet 1 --grain day
& $py -m scripts.forecasting train --release A2 --outlet 1 --dish 1 --grain week
& $py -m scripts.forecasting train --release B-full --outlet 1 --target revenue --grain day
& $py -m scripts.forecasting train --release B-full --outlet 1 --dish 1 --segment restaurant
& $py -m scripts.forecasting verify --full
Push-Location backend
try {
    & $py -m pytest -q tests/test_forecasting.py tests/test_forecast_db.py --tb=short
} finally {
    Pop-Location
}
```

CI installs the same pinned stack, requires fitted-model and disposable lifecycle cases to execute, and avoids public or full simulation inputs. The independent A2 script is a validation-only source control. It never publishes a run. The full verifier compares PostgreSQL observations, baseline and smoothing scores against those independent calculations.

## Forecast follow-up and fresh-checkout reproduction

For a new checkout, complete the Windows setup in [README](../README.md), then follow the [dataset guide](../data/README.md) to acquire the pinned A1 and A2 originals and generate and verify B-small and B-full using their recorded seed and default folder layout. No private company file is required. Use the opt-in initial setup in [analytics verification](#analytics-verification) and [operational verification](#operational-verification) to register and initialize missing reference releases and B-work on the designated development database. Only initialize missing data; preserve existing receipts and revisions. Then run the forecast verification above. Routine CI uses temporary fixtures and does not obtain full sources or train the full sample.

The successful local Windows run measured 156 series. Phase 10 must verify model, cutoff, metric, origin, uncertainty and revision display, stale and unavailable states, public/simulated separation and actual dashboard latency. Phase 12 must verify sustained load, temporary I/O, resource observations, training and inference replay and concurrency, operational isolation, stale handling and recovery. Preserve the current evaluation split and avoid tuning on its reserved test block. Future improvements require a separate protected evaluation protocol.

## Customer verification

Run from Windows PowerShell 5.1 with the existing Docker PostgreSQL service healthy and ports 3001 and 8001 free. The full procedure runs the existing regression harness with disposable database tests, applies the forward migration if required, checks the preserved imports, fits and appends one B-full simulated run, reopens connections, replays and checks live responses. Enter the existing chinar_owner password only at the local prompt. No development reseeding. The existing pinned forecast stack supplies sklearn. Add -Install only if dependencies are missing.

```powershell
Set-Location D:\Projects\chinar-hospitality-intelligence
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\verify_customers.ps1 -Upgrade -Full
if ($LASTEXITCODE -ne 0) { throw 'Customer verification failed' }
```

For individual diagnostics in a fresh shell at the same root, set the import path first. The first invocation uses simulated files only. The second reads existing releases and checks short-window reports plus live APIs at schema head. The third explicitly fits and verifies B-full at the given exclusive cutoff. Each database fit appends history. Omit --end to use the release close. A custom historical end performs fit and replay only after the shared checks.

```powershell
$env:PYTHONPATH = "$PWD;$PWD\backend"
.\.venv\Scripts\python.exe -m scripts.customers --full --source-only
.\.venv\Scripts\python.exe -m scripts.customers
.\.venv\Scripts\python.exe -m scripts.customers --full --end 2026-01-01
```

[Verification evidence and limitations](PHASE_09_REPORT.md).

## Phase 12 integration, performance & recovery verification

Run the consolidated Windows PowerShell 5.1 verification gate from the project root with Docker PostgreSQL `17.12` healthy and ports `3001` / `8001` free (never resets persistent `chinar_dev`):

```powershell
Set-Location D:\Projects\chinar-hospitality-intelligence
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\verify_phase12.ps1 -Benchmarks -RehearseRestore
```

- Runs `scripts/api_data.py` pre/post-check verifying `6` datasets (`B-chinar` rev `>= 1`), `224` forecast runs, and `2` segment runs remain preserved.
- Executes [verify_database.ps1](../scripts/verify_database.ps1) `-Existing` (`pip check`, `ruff check . ../scripts`, `alembic heads`, complete `pytest` including `test_security_phase12.py`, `test_powerbi_pbip.py`, `test_reports.py`, `test_chinar_workspace.py`, frontend `lint`/`typecheck`/`vitest`/`next build`, live stack outage/recovery Chrome test via `check_stack.py`, and Git whitespace checks).
- Executes `scripts.verify_dashboard` across all 12 screens (`persistent` mode against `B-chinar`, plus `disposable` mutation lifecycle verifying UI writes, PDF/CSV/Power BI ZIP downloads, browser refresh persistence, logout, and `401` rejection).
- With `-Benchmarks`, runs a local concurrency probe (`N = 4, 8, 16`) across mixed `/overview`, `/profitability`, `/inventory/reorder`, and `/waste/analysis` routes asserting `0` HTTP `5xx`/`4xx` errors.
- With `-RehearseRestore`, executes `pg_dump -Fc` and `pg_restore --exit-on-error` into an isolated `chinar_restore_*` database and asserts `v_bi_reconciliation_summary` parity before dropping the temporary database.
- CI integration (`tests/disposable.py::disposable_work`) automatically generates isolated temporary `B-small`/`B-work` fixtures when gitignored `data/generated/small/` is absent on a fresh checkout.

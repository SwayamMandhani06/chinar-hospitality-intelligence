# Phase record · Chinar Intelligence

## 24 December 2026 - Phase 11 Power BI Integration, Business Reporting & Analytical Exports

**Technical Verdict: PASS on Windows (persistent `chinar_dev` upgraded to `0007_bi_reporting_views`; all automated checks passed; user confirmed Power BI Desktop `2.161.851.0` open & `chinar_reader` refresh; manual Git publication pending).** Phase 11 was authorized at `8cc87af5eb85d937dbafbe9048410eafea9a9fe4`. No Phase 12 work, deployment, or post-Phase 12 audit performed. See [Phase 11 report](PHASE_11_REPORT.md), [Power BI guide](POWER_BI_GUIDE.md), and [API specification](API_SPEC.md).

- **Regression, Fonts & Reproducibility Fixes**: Switched [frontend/app/layout.tsx](../frontend/app/layout.tsx) to `next/font/local` using self-hosted `8` `frontend/app/fonts/*.woff2` assets under SIL OFL 1.1 with copyright attribution recorded in [frontend/app/fonts/LICENSE.txt](../frontend/app/fonts/LICENSE.txt), enabling offline Next.js production builds (`npm run build` exits `0`). Kept `backend/requirements.txt` (`f3958e68...`) unchanged and placed reporting dependencies (`reportlab==4.4.1`, `pillow==13.0.0`, `chardet==7.8.0`) in `backend/requirements-etl.txt` (inherited by `requirements-forecast.txt`) so pinned `B-small`, `B-full`, and `B-chinar` manifest hashes remain invariant.
- **Power BI SQL Star Schema (`0007_bi_reporting_views`) & Editable PBIP Project**: Created 19 `WITH (security_invoker = true)` views separated by order/line/lot/movement/event/waste/expense/shrinkage/forecast/segment grains (`SELECT` on 17 public views and non-PII `model_run`, `forecast_run`, aggregate `segment_run` granted to `chinar_reader`; private `v_bi_dim_customer`, `v_bi_fact_customer_rfm`, `customer`, and `segment_assignment` blocked from `chinar_reader`). Generated complete editable Power BI project [powerbi/Chinar_Hospitality_Analytics.pbip](../powerbi/Chinar_Hospitality_Analytics.pbip) (`Chinar_Hospitality_Analytics.SemanticModel/` TMDL `1567` with 18 tables (`17` view tables + `_Measures`), 25 relationships, 66 DAX measures covering `K01`–`K34`, dual `ConnectionMode = "PostgreSQL" | "SnapshotFolder"`; and `Chinar_Hospitality_Analytics.Report/` PBIR `4.0` with 9 main interactive pages **Executive Overview**, **Sales and Revenue**, **Menu Performance**, **Profitability**, **Inventory and Procurement**, **Catering Analytics**, **Food Waste**, **Demand Forecasting**, **Customer Intelligence**, plus **Dish Drill-Through** with `Back` `actionButton` and **Chinar KPI Tooltip**, in-canvas `pageNavigator` bar, `149` non-overlapping visuals, and Chinar theme). Fixed `model.tmdl` `ref table` / `ref expression` column-`0` formatting (`InvalidLineType: Unexpected line type: ReferenceObject!`), validated all `168` PBIP/PBIR JSON files (`0` errors) against official Microsoft schemas, and verified semantic model deserialization via installed Power BI Desktop `2.161.851.0` `Microsoft.PowerBI.Tabular.dll` (`TmdlSerializer.DeserializeDatabaseFromFolder`: `18` tables, `66` measures, `25` resolved relationships, `6` expressions, `0` errors). Interactive GUI open/refresh/`.pbix` save in Power BI Desktop remains pending user verification.
- **Web Reports Hub, Multi-Page PDF, Analytical CSV & Portable Power BI Package**: Implemented `backend/app/reports/` (`preview`, `business` PDF, `exports/{export_table}`, `snapshot` `.zip` bundling `Chinar_Hospitality_Analytics.pbip` defaulted to `ConnectionMode = "SnapshotFolder"` alongside 17 CSVs and SHA-256 manifest) with `has_permission("export")`, `REPEATABLE READ` isolation, Unicode `₹` TTF font support + `"INR "` ASCII fallback, `Page X of Y`, logo, KPI grids, vector charts, wrapped tables, concise simulated-data disclosure, and OWASP formula neutralization. Added `frontend/app/reports.tsx` + navigation entry (`Reports`).
- **Verification Results & Phase 12 Investigation Items**:
  - User-confirmed persistent Windows `.\scripts\verify_dashboard.ps1` exited `0`: `0007_bi_reporting_views` live on persistent `chinar_dev`, PostgreSQL `17.12` healthy, `279` backend tests, `16` frontend tests, all `4` Playwright browser tests (persistent + disposable workflows, report preview/PDF/CSV/Snapshot export), and preservation of all `6` dataset releases, `224` forecasting runs, and customer segmentation artifacts passed. Recorded **Phase 12 performance investigation items**: observed initial inventory reorder latency of **`13.7 seconds`** and initial KPI reconciliation execution time of **`~7 seconds`**.
  - Reconciled Git working tree: `26` modified tracked files and `241` intended untracked files (`9` font/license files, `218` `powerbi/` files with `**/.pbi/` ignored via `.gitignore` and excluded from Snapshot `.zip`, `14` backend/frontend/docs/scripts files; `frontend/AGENTS.md` and `frontend/CLAUDE.md` excluded). Fixed `OFFSET 0` `CROSS JOIN LATERAL` PostgreSQL RLS ordering (`87.1 ms` `v_bi_fact_sales_orders`, `7,816` waste / `374` forecast / `2` segment rows), `timestamptz` -> `type datetimezone`, `v_bi_fact_forecasts` `"day"` extraction, `v_bi_fact_customer_segments` `mean[0..2]` extraction, aligned `test_powerbi_pbip.py` with Power BI Desktop `2.161.851.0`'s saved `compatibilityLevel: 1606` + `LocalDateTable_*` additions, verified full regression suite (`282` backend + `16` frontend + Playwright) after final edits, and received user confirmation of Power BI Desktop verification.

## 21 December 2026 - Phase 10 complete product redesign, data consolidation & verification

**Technical PASS on Windows (awaiting review and manual Git publication gate).** The user confirmed Phase 09 publication (`ffdf4b9`) and authorized comprehensive Phase 10 product redesign, authentication/RBAC, 1-year business workspace (`B-chinar-513d6eeeaacf52`), reviewer Excel workbook, persistent operations, verification fixes, and root `npm run dev` startup. No staging, commit, push, or Phase 11 work performed. See [Phase 10 report](PHASE_10_REPORT.md), [dashboard guide](DASHBOARD.md), and [verification procedure](TESTING.md#dashboard-verification).

- **Backend, Auth & Schema**: Migration `0006_workspace_auth` adds `admin_user` and `auth_session` (forced RLS, `SELECT, INSERT, UPDATE` to `chinar_app`), cookie+CSRF authentication (`scrypt`, lockout rate limit, RBAC), unified `GET /api/v1/workspace`, `.xlsx` export/import, and audited operational write extensions (`orders/record`, `customers`, `dishes`, `PATCH dishes/{id}`). Preserved `A1`, `A2`, `B-small`, `B-full`, `B-work` and all `156` historical forecast runs + `1` `B-full` segment run.
- **Data & ML**: Generated & imported `B-chinar-513d6eeeaacf52` (`2025-12-01`–`2026-11-30`, `623,362` records grounded in 10 verified `chinarhospitality.com/dine-in` items + 18 Kashmiri simulated dishes), produced `artifacts/Chinar_Hospitality_Business_Data.xlsx` (30 sheets, SHA-256 `2e6c6a3b84adb684cabcb98a97b6ba9463030c1e58ccccd4c2c038e3dccdcbaa`, 1:1 reconciled with PostgreSQL), and trained `68` forecast + `1` 180-day KMeans segment runs.
- **Frontend & Verification**: Complete luxury hospitality redesign in English (`Chinar`), incorporating the original Chinar logo (`frontend/public/chinar-logo.png`), falling sketch Chinar leaves (`frontend/app/leaves.tsx`), `Cormorant Garamond` + `Plus Jakarta Sans` + `JetBrains Mono` typography, animated SVG/Recharts transitions, clean subtitle-free panels, removing manual token UI and `/status`. Resolved Windows port diagnostics (`Get-NetTCPConnection`), Playwright `[role="alert"]:not(#__next-route-announcer__)`, `B-chinar` manifest synchronization (`7D`/`1M`/`3M`/`1Y` multi-horizon updates), mobile header height (`< 960px`), dark-theme hero contrast, and disposable `replenishment.py` un-analyzed CTE plan (`12.779s` -> `0.039s`).
- **Final `verify_dashboard.ps1` Run**: Exit `0` (`3m37s`). `pip check` exit `0`, `ruff check . ../scripts` exit `0`, `alembic heads` `0006_workspace_auth`, `275 passed` backend Pytest (`126.26s`, PostgreSQL 17.12), frontend ESLint (`0` warnings), TypeScript clean, `15 passed` Vitest (`2.62s`), Next 16.3.4 build clean, `check_stack.py` (`connectivity.spec.ts` `355ms` + `layout.spec.ts` `1.6s`), `verify_dashboard.py` persistent (`25.8s`, 22 inspected screenshots) + disposable mutation (`4.1s`, revision `1 -> 3`), and `git diff --check` exit `0`.

## 20 December 2026 - Phase 10 initial frontend pass (superseded above)

The user confirmed Phase 09 publication and passing CI with local main ffdf4b9 and authorized Phase 10 only. [Report, inventory and checklist](PHASE_10_REPORT.md) and [host checks](TESTING.md#dashboard-verification) apply. **Conditional pass for the frontend only. Gate remains open.** Build, lint, TypeScript, 20 frontend tests and two Chrome checks passed. Chrome covered a live outage and isolated layout fixtures. PostgreSQL was unreachable, with 220 backend passes, 15 failures and 35 errors. Docker denied pipe access. Live authenticated checks, migration cycle, preservation, timings and visual sign-off remain pending. The 26-file scope passed whitespace and sensitive-pattern checks. All 362 local Markdown references resolved. No publication or later phase authorized.

## 20 December 2026 - Phase 09 customer intelligence

The user confirmed Phase 08 publication and CI for the completed forecasting work at local main 7650deb. This supersedes the pending entry below. The user authorized Phase 09 only. [Customer evidence, file inventory and checklist](PHASE_09_REPORT.md) record the completed host verification. **Technical PASS on Windows.** All 270 backend tests, six frontend tests, Chrome, migration cycle and schema consistency passed. Persistent revision 1 B-full evaluation matched all 2,356 features and 129 cohort cells; run 1 and its assignments were persisted and replayed. All eight concurrent customer reads passed. All five releases and 156 forecast runs were preserved. Historical segment drift, production load and shared reporting remain limitations. The user approved technical acceptance and manual publication on 20 December 2026, subject to the final lightweight review. Publication and matching remote CI remain pending. No later work authorized.

## 20 December 2026 - Phase 08 Windows verification

The user confirmed Phase 07 publication and passing Actions, with local main at 3347247a4fae2a1c67edb4c5634b57a534d185eb. This supersedes the pending publication entries below. Phase 08 alone was explicitly approved. See the [implementation and file inventory](PHASE_08_REPORT.md), [protocol](FORECASTING.md) and [Windows command](TESTING.md#forecast-verification).

**Technical PASS on Windows.** The full host run passed 258 backend tests, six frontend tests, Chrome, migration and lifecycle checks. All 16 public A2 and 140 simulated B-full series were evaluated and persisted. The public site trees lost to simpler baselines on the holdout. Planning took 3574.66 ms locally. Review latency and forecast quality in downstream work. The user approved publication on 20 December 2026. Manual publication and matching CI remain pending. No later phase authorized.

## 20 December 2026 - Phase 07 final Windows verification

**Technical PASS. Manual publication approved and pending.** The [final report](PHASE_07_REPORT.md) records the completed Windows -Full run, 57 checklist entries, changed files and limitations. All 246 backend tests, six frontend tests and Chrome passed. The four references and B-work stayed at revision 1. Both simulated profiles reconciled, public restrictions held and all eight mixed reads passed. The verifier collected 55 timed HTTP responses and 38 B-full SQL plans plus a separate B-work plan. This supersedes the earlier blocked statuses below. Inventory and reorder latency and temporary block use remain monitoring items. The user approved publication on 20 December 2026. Publication and remote CI are pending. Phase 10 must assess dashboard latency and revision-aware workspace controls. Phase 12 must reassess sustained load, temporary I/O, intermittent 503s and full security and integrity. Phase 08 remains unauthorized.

## 20 December 2026 - Phase 07 sequential waste analysis

**Blocked pending live rerun.** Windows passed 244 backend tests, six web tests and Chrome. B-full waste analysis timed out before mixed load. The [latest report](PHASE_07_REPORT.md) records the grouped query, new regression coverage and 198 selected local passes. Rerun -Full without initialization. The previous concurrency issue and benchmarks remain open.

## 20 December 2026 - Phase 07 concurrent waste analysis

**Inventory timeout cleared. Mixed load blocked.** The latest Windows run passed 243 backend tests, six frontend tests and Chrome. B-work inventory returned 200 with one aggregation and all 104 positions matching B-small. Both profiles reconciled and A1/A2 restrictions passed. Seven of eight concurrent reads passed. B-full waste analysis returned 503 with PostgreSQL shared-memory error 53100. The [query change and verification record](PHASE_07_REPORT.md) require a host rerun before acceptance. No initialization or reimport is needed.

## 20 December 2026 - Phase 07 inventory follow-up

**Blocked pending host verification.** The [latest report](PHASE_07_REPORT.md) records 242 backend tests, six frontend tests and Chrome passing before another B-work inventory timeout. The query now materializes lot totals once. Ruff and 195 selected tests passed locally. PostgreSQL was unreachable from this session. The full host rerun must verify execution counts and reconciliation without reinitializing the workspace.

## 19 December 2026 - Phase 07 operations

**Regression passed. Persistent inventory verification blocked.** The user confirmed Phase 06 publication and CI, authorized Phase 07 on e35fd0555afa3ddcace18a1fb03e73acc613c5c8 and explicitly extended it to an isolated B-work simulation with audited commands. No other phase is authorized. See [report and changed files](PHASE_07_REPORT.md), [KPI matrix](OPERATIONS.md) and [Windows procedure](TESTING.md#operational-verification).

The first Windows run reached PostgreSQL 17.12 but stopped at the disposable reference revision test with 171 passes and one failure. Development remained at 0002_observations. Migration 0003 now reserves post-promotion writes for B-work even when reference IDs change. Offline checks pass. The direct live retry timed out before test setup.

Offline checks passed for both simulated profiles, 193 selected backend cases and six frontend cases. 48 backend cases were deselected. Docker access was denied and the local database timed out. The subsequent Windows rerun passed 241 backend tests, six frontend tests and Chrome. The migration and B-work initialization succeeded. All four references and B-work were at revision 1. Persistent inventory returned 503 after 10,122.1 ms. The simplified query, persisted comparisons, concurrent reads and plan checks need a full rerun without initialization. The host must verify these before approval. The original 503 is still unexplained. The working tree remains unstaged. Publication, CI and Phase 08 are separate gates.

## 19 December 2026 - Phase 06 sales and profitability

**Technical PASS. Manual publication approved and pending.** The user authorized Phase 06 only on base 6f25970fd8f0db878cb85045364e9bd746c5b90e following reported Phase 05 publication and CI. The Windows rerun cleared the logging regression, passed 216 backend tests, six frontend tests, Chrome and migration checks and committed all four releases at revision 1. Concurrent overview verification returned HTTP 503 before financial reconciliation and timing.

The [report](PHASE_06_REPORT.md) records the 47 criteria, changed paths and diagnostic follow-up. After a local connection timeout, the user ran the [resume procedure](TESTING.md#analytics-verification) successfully on Windows. All four sequential and eight concurrent overviews returned 200. The two simulated releases reconciled, public restrictions passed and the verifier recorded 60 timed HTTP requests and 59 grouped SQL plans. The earlier 503 remains unexplained. Diagnostics changed, while query behavior, timeouts and pool limits stayed unchanged. The user explicitly approved all 47 scoped criteria for manual publication with the known limitations. No repeat import, staging, push or Phase 07 work. Phase 12 retains cold/warm reliability, sustained-load and resource monitoring (especially the full overview), recovery checks and the independent audit. The non-blocking Starlette warning remains.

## 19 December 2026 - Phase 05 backend APIs

**Technical PASS - 38/38 applicable acceptance criteria satisfied. Manual publication approved and pending execution.** The user's conditional publication approval is satisfied by the targeted host verification. The user authorized Phase 05 only. Phase 04 was published at 46b31a12b8fef8c8477a16113b4143d06fc0b79d and [Foundation checks 7](https://github.com/SwayamMandhani06/chinar-hospitality-intelligence/actions/runs/50355509981) passed. Earlier entries describe prior checkpoints.

The [report](PHASE_05_REPORT.md) lists 21 intended files, all 38 classified criteria, commands and limitations. The Windows PublicCheck transcript confirms three passes in 9.02 s with no failures or skips. A1 CLI plus HTTP reads and A2 HTTP rollback, commit and replay passed against PostgreSQL 17.12. The earlier connection timeout is resolved by host evidence. 173 distinct backend cases have passing evidence across the earlier 171-case suite and the targeted three-case rerun, which included one existing case. No single 173-case full run is claimed. The supplied Windows run passed 171 backend tests, six frontend tests, one browser scenario, both migration comparisons, lint, build and Git checks. PostgreSQL 17.12 was healthy. The development public schema was empty. Live imports used disposable databases. No development initialization, publication, Phase 06 work or independent audit. The post-Phase 12 audit remains required.

## 18 December 2026 · Phase 04 local ingestion

**TECHNICAL PASS — 34/34. Manual publication approved; pending execution.** The user confirmed Phase 03 publication and authorized Phase 04 only. GitHub main archive 8af196d1f8e174468924eb8530e1c8a7d97968c3 matches [Foundation checks 6](https://github.com/SwayamMandhani06/chinar-hospitality-intelligence/actions/runs/50334798387), which passed. Older entries describe their respective checkpoints.

The [technical report](PHASE_04_REPORT.md) contains the reviewed change list, source and persisted counts, exceptions, migration results, recovery checks, timing evidence, limitations and 34 acceptance items. The [ETL guide](ETL.md) covers the approved sources and operator procedure. The final Linux regression passed 141 backend tests, six frontend tests, the production build and a healthy live browser scenario. The supplied Windows PowerShell 5.1 full run returned exit 0: PostgreSQL 17.12, 141 backend tests, six web tests, live Chrome, both migration comparisons, Compose, lint/build and Git checks passed. All four isolated imports and replays passed; seven full-scale query plans are recorded in the report. Criteria 28 and 30 are resolved. No publication or automatic migration of the user's development database. Phase 05 is unauthorized.

## 18 December 2026 · Phase 03 database implementation

**PASS. All 28 Phase 03 technical criteria met on 18 December 2026.** The user approved only Phase 03 and permanently assigned Git publication to the user. The user reports successfully running the Phase 02 publication procedure. The initial checkout was clean on main at feaf94a37d4ece1f77856915d304067f1a3ee192, matching the cached tracking ref. GitHub DNS failed. No remote hash or new CI result is independently confirmed.

The [report](PHASE_03_REPORT.md) lists all 15 modified and 13 new paths, results and all 28 criteria. One migration head, 37 tables and offline DDL comparison. Pip, Ruff, 63 non-integration tests including 41 dataset tests, web checks and unavailable-state Chrome passed. Docker engine access denied, readiness 503 and test database connection timeout. These restricted-shell failures are resolved by the user's Windows PowerShell 5.1 transcript. PostgreSQL 17.12 was healthy on loopback port 5433. All 99 backend tests passed in 13.36 s with one existing Starlette warning and no skips. Fresh upgrade, downgrade, re-upgrade and both drift comparisons passed. All six web tests, lint, type checking and production build passed. The frontend, health and readiness returned HTTP 200 and healthy Chrome passed in 2.5 s. All commands in the verification script exited 0. The 5,004-posting fixture used ix_movement_history for 25 rows with 0.040 ms execution and 0.236 ms planning time. No production-scale claim. See the [host evidence](PHASE_03_REPORT.md#successful-windows-host-verification). C01, I07 and N03 join the partial requirements. No independent audit. The post-Phase 12 audit remains mandatory.

Technical verdict recorded from supplied host evidence. Explicit user publication approval and the manual publication script remain pending. No staging, commit, push or Phase 04 work. The entries below are historical.

## 18 December 2026 - Phase 02 dataset review

**PASS. All 21 technical criteria met on 18 December 2026.** The attached Phase 02 brief authorized acquisition, profiling, deterministic simulation, verification and documentation. The user reviewed and explicitly approved committing and pushing the verified Phase 02 implementation on 18 December 2026. Phase 03 remains unauthorized. No import, migration, business service, dashboard, model or deployment. No new independent review. The post-Phase 12 audit remains mandatory.

Started on clean main at b6331f4c9842ee2ab2a1615a7f483830553acd6a. The formatting correction is present. [Foundation run 4](https://github.com/SwayamMandhani06/chinar-hospitality-intelligence/actions/runs/50283184313) succeeded on that commit. This result covers the old revision only. Live Git CLI comparison failed DNS resolution.

The [completion report](PHASE_02_REPORT.md) contains the changed-file list, environment, commands, exit codes, defects, fixes, counts, checksums, privacy review, complete acceptance checklist and Windows PostgreSQL verification. [Reproduction](../data/README.md) uses the project Python environment. I01 and I02 verified. N01, N02, N05 through N09 remain partial. The restricted shell returned 503. The user's Windows PowerShell transcript resolves criterion 17. Compose reported healthy, all 62 backend tests passed in 7.06 s with one Starlette warning, and Chrome passed the healthy verify-only check in 4.5 s. The outage cycle was not repeated. Publication approval is recorded. The entries below are historical.

### Approved publication review

- User approved Phase 02 publication on 18 December 2026. The requested commit subject is Add hospitality datasets and reconciliation checks.
- Final focused rerun from backend using the project Python environment: the exact CI command python -m ruff check . ../scripts exited 0. python -m pytest -q tests/test_datasets.py exited 0 with 41 passed in 19.50 s. Previous live Windows regression and full generation evidence remain applicable. No full regeneration or outage was repeated.
- Reviewed 71 publication candidate paths, including 31 changed or new paths. Rechecked all 60 manifest hashes and simulated generator identity. Publisher attribution and CC BY 4.0 confirmed against both versioned release pages. Staff values suppressed, category labels reviewed, raw and generated data, credentials and caches excluded. Limited pattern checks found only synthetic test fixtures.
- GitHub browser shows main at b6331f4c9842ee2ab2a1615a7f483830553acd6a and Foundation run 4 successful. No Phase 02 run exists yet. Git CLI live remote check failed DNS. Staging the exact 31 intended paths failed with exit 128 because .git/index.lock creation was denied. Index remains empty. No new commit or push was performed. Publication requires normal Windows PowerShell staging, staged review, commit, push and live hash comparison. Do not infer new CI success from the prior run.
- Technical verdict PASS. No later phase or requirement is authorized.

## 18 December 2026 · Phase 01 foundation

**Phase 01 technical verification PASS. Automatic database recovery PASS.** The user reviewed the results and approved the commit and push to main. Remote CI is pending GitHub publication. Phase 02 has not started and requires separate approval. The independent Antigravity audit is scheduled after Phase 12 and before deployment.

The user reported manually publishing the initial commit after the earlier environment restriction. At entry the project was clean on main, with repository-local .git and both HEAD and the cached origin/main at `8355962348cde2e9aaff2483404d50d9d5b2c553`. Live `git ls-remote origin refs/heads/main` failed DNS resolution. The previously recorded separate metadata location is historical. No Git initialization, metadata relocation or history rewrite was performed in this phase.

### Work and scope

- N01, N06, N07, N08 and N09 are Partial. All business rows are Planned. No business data, tables, migrations, analytics, dashboards, forecasts or cloud resources were created.
- Backend contains app initialization, settings, SQLAlchemy lifecycle and probe, JSON request events, sanitized failures, restricted CORS, dev-only OpenAPI, Alembic scaffolding and pytest tests. Frontend contains the responsive Next.js status page, typed API checks, unit tests and live Playwright scenario.
- Added Compose, separate environment examples, role bootstrap SQL, local settings helper, outage and recovery check, a GitHub Actions workflow and the npm lock. Tests live alongside each package. No empty data or root test placeholders. Existing ignore and line-ending rules cover the new layout.
- Updated README, architecture, API specification, decisions, testing, traceability and this record. See the setup and test guides for commands and the decision register for exact installed versus proposed versions.

### Foundation verification on 18 December 2026

The follow-up is limited to Phase 01. Tests used the existing environment. No package installation, volume deletion, password rotation or unrelated service changes occurred during this follow-up.

- Windows host evidence supplied by the user showed separate Docker services occupying 5432 (PostgreSQL), 8000 (scheduler) and 3000 (Grafana). Port 8000 served the OpenAPI title Scheduler Service. The 404s came from the wrong server. Both Chinar GET paths were present in the factory's OpenAPI schema. No routing change was needed.
- Exclusive loopback binds succeeded on 5433, 8001 and 3001. Updated Compose, private settings, both example files, backend defaults, CORS, unit fixtures, Next scripts, Playwright, stack checker and CI. The setup helper copies the examples. The SQL test uses application settings. The internal database port remains 5432. Verified the rendered port mapping, credentials agreement without displaying values, and the versioned URL in the built JavaScript. No conflicting shell overrides were observed here.
- Ruff fixed I001 by removing the blank line between Alembic and application imports. Added a wheel exclusion. The stack checker now specifies the Compose file, project and service. It restarts the existing container in a finally block. Its optional launch mode checks API identity and manages temporary server processes.

| Check from project root | Evidence |
|---|---|
| Dependencies | Project Python pip check exited 0. All 10 backend pins and all frontend direct versions match. See [versions](DECISIONS.md). Starlette 1.8.0 prefers httpx2 but its HTTPX fallback remains functional. One warning, no suppression or upgrade. |
| Configuration and static checks | docker compose config --quiet, python -m ruff check backend scripts and python -m alembic -c backend/alembic.ini heads exited 0. No revision heads expected. |
| Isolated backend | python -m pytest backend -q -m "not integration" exited 0 with 20 passed, one deselected and one warning after recovery changes. Includes simulated browser failure cleanup, transient and persistent engine failure and verification without an outage. |
| Restricted shell | Docker engine pipe access denied. Alembic current timed out on 5433. Before the three recovery tests were added, full pytest exited 1 with 17 passed and one live readiness failure (503), including on retry after host setup. These results are specific to the restricted environment. |
| Windows PowerShell evidence provided by user | docker compose -p chinar-intelligence -f compose.yaml up -d --wait postgres and ps postgres showed a healthy postgres:17 container at 127.0.0.1:5433. pytest backend -q -m integration gave one passed, 17 deselected and one warning. Readiness ran SELECT 1. A second query verified database, role, major version and absence of superuser, create database, create role and bypass RLS powers. |
| Frontend | npm.cmd --prefix frontend run lint, run typecheck, test and run build all exited 0. Six Vitest cases passed. Webpack production build generated three static pages including framework output. |
| Restricted shell HTTP and Playwright | Uvicorn and Next production started on the new ports. Frontend and health returned 200. Readiness returned 503 and the checker aborted before any stop. Healthy Chrome case failed on 503. With EXPECT_DB_DOWN=1, one real Chrome case passed in 7.7 seconds including connected API, unavailable PostgreSQL, retry and mobile width. Temporary servers closed. |
| Windows live run supplied by user | Alembic current exited 0. Full pytest passed all 18 then-existing tests with one warning. The launch checker verified the OpenAPI title and paths and frontend HTTP 200. Chrome passed healthy (health 200, readiness 200) and again after stopping only chinar-intelligence-postgres-1 (health 200, readiness 503). Both cases included mobile retry. |
| Recovery interruption | The finally block called Compose start --wait. The Docker Desktop API returned 502 during container listing, then the Linux engine pipe disappeared. Stack exit 1. The exact engine failure cause is unknown. Added bounded restart retries and --verify-only to check recovery without another interruption. Unit coverage of retries does not establish live automatic recovery. |
| Windows recovery evidence provided by user | Scoped Compose start --wait restored the existing container to healthy in 5.7 seconds. Final pytest backend -q passed 21 tests (20 unit and one real integration, one deprecation warning, no skips). python scripts/check_stack.py --launch --verify-only exited 0. Fresh API and web processes returned health, readiness and frontend HTTP 200. Chrome passed the restored state including retry. PostgreSQL was left healthy. |
| Final Windows PowerShell run supplied by user | `python scripts/check_stack.py --launch` exited 0. The same API process stayed live throughout. Chrome passed before the outage (5.1 s), while only the project database was stopped (19.2 s) and after automatic recovery (3.4 s). Health stayed at 200. Readiness changed from 200 to 503 DATABASE_UNAVAILABLE and back to 200. Compose restored PostgreSQL in 5.8 s without manual intervention. Final ps showed the container healthy on 127.0.0.1:5433. No retry was needed. |
| Repository | git status -sb and Git read access succeeded. HEAD and cached origin/main still match the initial commit. Metadata is read-only here. No write test, staging, commit, push or live GitHub comparison in this follow-up. Both Git whitespace checks passed, staged diff empty. Separate no-index checks covered 33 new files. |
| Limited static review | 52 candidate files and 22 client outputs checked against generated credentials and common secret patterns. No matches. Ignore checks cover wheels, settings, dependencies, caches and build output. Checked local links, tables, 63 matrix IDs, both YAML files and registry URLs and integrity fields for 576 npm packages. |

### Acceptance and recovery

| Criteria | Final observation |
|---|---|
| 1 through 4, 11 through 13 | Installed tools, layout, lint, type checking, production build and local configuration checks passed. |
| 5 through 10 | Storage, real role queries, live API and UI, outage and restored state verified on Windows. The revised checker completed all three states in one uninterrupted run. |
| 14 | Startup verified in the existing workspace. Fresh-machine installation verification is deferred to Phase 12 and remains untested. |
| 15 and 17 | Documentation and scope checked. All business requirements remain Planned. |
| 16 | Commit and publication approved. Verify the live remote hash and CI after pushing. |

Use the [Windows verification procedure](TESTING.md) with the installed dependencies. No Linux CI, fresh clean-machine rehearsal or independent audit result is claimed.

## Historical checkpoint

**18 December 2026 · Approved Phase 00 planning checkpoint**

The user reviewed the planning package and authorized final documentation updates, version control and the initial GitHub push. The original internal planning review passed all 12 checks. Phase 01 still requires explicit approval. Phases 01–14 have not started. All 63 requirements remain Planned. No application capability is verified or implemented.

Codex leads development, testing and verification. Earlier Antigravity investigations are optional for complex issues. The comprehensive independent Antigravity audit is scheduled after Phase 12 integration and system testing and before Phase 13 deployment. No independent audit has occurred.

## Deliverable and evidence register

The workspace was initially empty, including hidden entries. The original planning review covered the two root documents and 15 planning documents indexed in [README](../README.md). Finalization adds only Git configuration and version control.

| Phase 00 acceptance check | Design evidence | Review scope |
|---|---|---|
| All business modules | [Specification](PROJECT_SPEC.md) and [matrix](TRACEABILITY.md) | A–J plus cross-cutting requirements |
| End-to-end data processing | [Architecture](ARCHITECTURE.md) and [API](API_SPEC.md) | Preview, atomic commit, scoped query, refresh, model and reporting paths |
| Source limitations and provenance | [Dataset review](DATASET_STRATEGY.md) | Versioned sources, previews, licences, unverified fields and inspection procedure |
| Dataset isolation | [Security](SECURITY_AND_PRIVACY.md) and schema | Composite keys, row policies, API, reports, models and negative tests |
| Storage supports business calculations | [Schema](DATABASE_SCHEMA.md) and [dictionary](DATA_DICTIONARY.md) | Sale and credit grain, event links, costs, movements, identities and forecasts |
| Unambiguous KPI definitions | [KPI contract](KPI_DEFINITIONS.md) | Scope, formulas, missing values, refund treatment, divisors and duplication risks |
| Leakage-resistant modelling | [Model plan](ML_STRATEGY.md) | As-of data, validation origins, maturity lag, separate holdout and forecast labels |
| Dependency order | [Roadmap](ROADMAP.md) | Sequential gates and delayed integration of operational costs |
| Every requirement has verification | [Test plan](TESTING.md) and matrix | Per-ID acceptance and verification, no implementation claims |
| All required planning files | [Index](../README.md) | Exact path inventory and local links |
| No premature implementation | [Contributor rules](../AGENTS.md) and workspace inventory | Planning documents and repository configuration only |
| Assumptions and unresolved decisions | [Register](DECISIONS.md) and [demo plan](DEMO_PLAN.md) | Source uncertainty, runtime compatibility, model eligibility, Desktop and hosting |

## Original planning verification

Working directory was D:\Projects\chinar-hospitality-intelligence. The review used the following evidence.

- PowerShell inventory with `Get-ChildItem -Force -Recurse` and a separate exact path comparison. Initial `git status --short --branch` returned the expected non-repository diagnostic. Read-only version queries reported Python 3.12.10, Node v24.18.0 and Git 2.55.0.windows.3. These are observed host tools only.
- Consulted both Mendeley release descriptions, file listings, selected hosted previews and official technology references. A local HTTP metadata attempt failed at DNS resolution. Browser inspection verified partial headers and the A2 visible date range. No raw files were acquired. A1 ticket identity, financial fields and cost coverage remain Phase 02 checks.
- An in-memory `python -B -` documentation check exited 0. It compared the complete path set to the brief, decoded all 17 files as UTF-8, checked 53 local link occurrences and README reachability, checked consistent column counts in 29 tables and checked three Mermaid block types and fences. Diagram rendering and continued external URL availability are unverified.
- The same check found 52 functional and 11 non-functional unique IDs with eight populated fields and Planned status, 15 sequential phases with six fields each, 34 sequential KPI definitions with no undefined KPI references, 12 acceptance rows and 12 permanent QA steps. Four hypothetical arithmetic examples were independently checked. These are documentation checks only.
- Manual review traced a sale and its credits, an event billed through orders, preparation through serving and waste, a replayed import, a scoped report and an as-of forecasting split. Corrected optional ticket lines for cancellations, explicit order dates, weather grain, batch closure and one-time serving allocation. Separated the Phase 06 formula checks from Phase 07 operational reconciliation.

To repeat independently, enumerate all paths including hidden entries and compare with the README index plus README itself. Resolve each relative link from its containing file. Split matrix rows on vertical bars and check unique contiguous IDs by group, populated criteria, planned methods and valid phase numbers. Compare roadmap order to 00–14 and KPI IDs to K01–K34. Recalculate the four test examples and trace the listed flows across the contracts. No executable verification files are retained in this documentation-only phase.

**Implementation evidence** — no application tests, migrations, model training, dependency installation, infrastructure changes or deployment. No test pass count or performance claim exists for the application.

## Approved finalization and Git setup

- Updated AGENTS, README, roadmap, decisions, testing, traceability and this record. Removed trailing whitespace in the project specification. Added `.gitignore` and `.gitattributes`. N01 and N08 govern this workflow. Application delivery status is unchanged.
- Verified Git 2.55.0.windows.3 and the existing author configuration. No global settings changed. The project directory denied creation of `.git`, so local Git metadata was initialized separately with the original project as working tree. The project branch is `main` and `origin` points to [the designated repository](https://github.com/SwayamMandhani06/chinar-hospitality-intelligence).
- GitHub displayed an empty repository during inspection. The local Git client could not resolve github.com during the remote check. Publication and synchronization require a successful push and a matching live remote hash. This pre-commit record makes no claim that the push succeeded.
- The in-memory working-tree check (`python -B -`, exit 0) matched the 19-file allowlist, 55 local links, 29 Markdown tables, 63 unique Planned requirements, 34 KPI definitions, 15 roadmap phases, 12 QA steps and the revised audit and Git rules. A text scan found no credential or confidential-record pattern matches. `git check-ignore --no-index --stdin` excluded 32 sample paths and left 35 trackable, including safe examples and migrations. Recheck the staged snapshot, then report the commit, push and clean-tree results separately.

## Phase 00 authorization boundary at handoff

Only an explicit Phase 01 approval authorizes setup. Subsequent phases each require their own approval. The public release profiles, installation compatibility, database operations, business calculations, evaluated forecasts and live walkthrough all require future evidence. Do not infer implementation status from this planning record.

For future entries record scope and approval, changed files and requirement IDs, command and working directory, environment versions, exit codes, passed/failed/skipped counts, defect and rerun details, evidence location, independent review findings, residual risk and gate verdict.

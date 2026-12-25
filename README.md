# Chinar Intelligence

**AI-Powered Sales, Revenue, Inventory & Business Intelligence System for Restaurant & Catering Services**

Chinar Hospitality and Catering Services · Data Analytics Intern · Independent college review

**Phase 12 Integration, Security, Performance Optimization & Comprehensive Testing implemented (`Technical PASS` awaiting final confirmation, mandatory post-Phase 12 independent Antigravity audit, and manual Git publication).** See [Phase 12 report](docs/PHASE_12_REPORT.md), [Performance Benchmark](docs/PERFORMANCE_BENCHMARK.md), [Security Review](docs/SECURITY_AND_PRIVACY.md#phase-12-security-review-report), and [Deployment & Backup Guide](docs/DEPLOYMENT_READINESS.md). Use `.\scripts\verify_phase12.ps1 -Benchmarks -RehearseRestore` for the consolidated Phase 12 regression gate.

**Phase 11 Power BI star schema, editable PBIP/PBIR/TMDL project, business reporting, PDF generation, and analytical CSV exports implemented** on `main` (`0007_bi_reporting_views`). PostgreSQL migration `0007_bi_reporting_views` adds 19 `WITH (security_invoker = true)` views with strict `chinar_reader` isolation; `backend/app/reports/` provides live report preview, multi-page `reportlab` PDFs, full-scope allowlisted CSV exports, and portable checksummed Power BI `.zip` packages; `powerbi/Chinar_Hospitality_Analytics.pbip` provides the complete 11-page editable PBIR/TMDL project (`9` main pages with `pageNavigator`, `Dish Drill-Through`, custom tooltip, `66` DAX measures covering `K01`–`K34`, dual `PostgreSQL` / `SnapshotFolder` modes, `168` JSON files validated with `0` errors against official Microsoft schemas, and verified via Power BI Desktop `2.161.851.0` `TmdlSerializer` + live refresh) documented in [POWER_BI_GUIDE.md](docs/POWER_BI_GUIDE.md); and the frontend **Reports** screen integrates all exports cleanly. See [Phase 11 report](docs/PHASE_11_REPORT.md).

**Phase 10 product redesign, data consolidation, authentication, and full Windows verification passed locally** and are verified on `main`. See the [dashboard guide](docs/DASHBOARD.md), [Windows checks and launch](docs/TESTING.md#dashboard-verification), and [Phase 10 report](docs/PHASE_10_REPORT.md). The primary client-facing workspace runs on `B-chinar-513d6eeeaacf52` (`2025-12-01` through `2026-11-30`, 623,362 simulated Chinar Hospitality & Catering rows), while immutable public benchmarks (`A1`, `A2`) and `B-small`/`B-full` remain preserved and separated in PostgreSQL.

**Earlier forecasting work passed Windows verification.** Read the [experiment design](docs/FORECASTING.md), [host procedure](docs/TESTING.md#forecast-verification) and [current results](docs/PHASE_08_REPORT.md). The backend supports scoped evaluation and point forecasts. Public A2 and simulated B results stay separate. No Chinar accuracy claim.

The user confirmed Phase 07 publication and passing Actions for the operational implementation. See the [operating guide](docs/OPERATIONS.md), [Windows procedure](docs/TESTING.md#operational-verification) and [evidence and checklist](docs/PHASE_07_REPORT.md). Keep the four references immutable. Only B-work accepts operational commands.

The user confirmed Phase 06 publication and CI. The earlier intermittent HTTP 503 remains unexplained. See the [KPI matrix](docs/ANALYTICS.md), [seven read routes](docs/API_SPEC.md#historical-analytics), [operator access](docs/SECURITY_AND_PRIVACY.md#local-operator-access), [host verification](docs/TESTING.md#analytics-verification) and [technical report](docs/PHASE_06_REPORT.md). The API never migrates or imports at startup. Public and simulated releases are separate. These figures do not describe Chinar finances.

For the earlier targeted public-source check run `.\scripts\verify_api.ps1 -Mode PublicCheck`. Use Windows PowerShell 5.1 and run `.\scripts\verify_api.ps1` for [API verification](docs/TESTING.md#api-verification). Run `.\scripts\verify_etl.ps1` for small-profile verification or add `-Full` for both simulated profiles, the two pinned public sources and the query workload. Verification uses disposable databases. Existing demonstration data stays in place.

The intended demonstration follows an import from source rows to a persisted change, a reconciled dashboard and a report. Public restaurant observations and simulated hospitality operations will always be labelled separately. Neither represents Chinar's records.

## Windows setup

Use a normal PowerShell terminal in the project root. The following commands require Python 3.12, Node 24 with npm, Git and Docker Desktop with its Linux engine running. Check `docker info` for a Server section. If the engine pipe is missing, open Docker Desktop from Start and wait for the engine to run. If startup fails, review Docker Desktop's diagnostics before changing system settings. Network access to PyPI, npm, Docker Hub and the Playwright browser distribution is required for a fresh install.

For a new checkout, run `git clone https://github.com/SwayamMandhani06/chinar-hospitality-intelligence.git` and enter the cloned directory **after this revision is published**. For an existing checkout, skip cloning. Install the pinned forecasting requirements overlay below before verification. Use the [verification procedure](docs/TESTING.md) below. Stop on any failed command. Use the virtual environment directly without changing PowerShell execution policy.

~~~powershell
Set-Location D:\Projects\chinar-hospitality-intelligence
python --version
node --version
docker info
python -m venv .venv
python scripts\setup_env.py
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-forecast.txt
.\.venv\Scripts\python.exe -m pip check
npm.cmd --prefix frontend ci
Push-Location frontend
npx.cmd playwright install chromium
Pop-Location
docker compose config --quiet
docker compose up -d --wait postgres
docker compose ps
~~~

If the local environment already exists, reuse it and skip the venv creation. The setup helper creates missing files only. Keep the same root `.env` while reusing the database volume. The role initialization script runs on the first initialization of an empty volume. Updating passwords in a file alone does not rotate existing PostgreSQL credentials. Never remove a volume to resolve a connection issue.

## Start and stop

For normal local development after first-time setup (`pip install`, `npm ci`, Alembic upgrade, `B-chinar` import, and administrator initialization via `.\.venv\Scripts\python.exe -m scripts.init_admin`), start PostgreSQL (`5433`), FastAPI (`8001`), and Next.js (`3001`) with a single root command:

~~~powershell
npm run dev
~~~

`npm run dev` runs [scripts/dev.mjs](scripts/dev.mjs), verifies `.env` and `frontend/.env.local`, ensures the existing `chinar-intelligence` PostgreSQL container is running without resetting or reimporting data, validates that ports `8001` and `3001` are free, and launches both servers cleanly. Open the [Chinar Hospitality & Catering workspace](http://127.0.0.1:3001), [development API docs](http://127.0.0.1:8001/docs), [health](http://127.0.0.1:8001/api/v1/health), or [readiness](http://127.0.0.1:8001/api/v1/ready). The public `/status` screen has been removed from the client interface while preserving backend `/health` and `/ready` infrastructure checks.

To stop only PostgreSQL while keeping its persistent volume, press `Ctrl+C` in the `npm run dev` terminal and run:

~~~powershell
docker compose -p chinar-intelligence -f compose.yaml stop postgres
~~~

For first-time local administrator setup (minimum 12-character password):

~~~powershell
.\.venv\Scripts\python.exe -m scripts.init_admin --username admin --email admin@chinarhospitality.local --display-name "Chinar Administrator"
~~~

To regenerate or inspect the reviewer-ready Excel workbook (`artifacts/Chinar_Hospitality_Business_Data.xlsx`, 30 worksheets) and manifest (`artifacts/Chinar_Hospitality_Workbook_Manifest.json`):

~~~powershell
.\.venv\Scripts\python.exe -m scripts.hospitality.chinar_validate
.\.venv\Scripts\python.exe -m scripts.hospitality.chinar_workbook
~~~

## Configuration

| File and variable | Purpose |
|---|---|
| Root `.env` · `POSTGRES_PASSWORD` | Local PostgreSQL bootstrap credential, generated separately from the app password. Used by Compose only. |
| `POSTGRES_DB`, `DB_USER`, `DB_PASSWORD` | Dedicated database, non-superuser role and local password. Defaults to chinar_dev and chinar_app. Require a password of at least 16 characters. |
| `DB_HOST`, `DB_PORT` | API connection address, normally 127.0.0.1 and 5433 (container port 5432). DB_PORT also controls the loopback host mapping. |
| `DB_DRIVER` | Optional, defaults to psycopg 3. Explicit psycopg2 is supported only for the documented offline diagnostic with its separate driver installed. |
| `APP_ENV` | development enables OpenAPI and Swagger. test and production disable both. |
| `CORS_ORIGINS` | JSON array of explicit frontend origins. Defaults in the template allow localhost and 127.0.0.1 on port 3001. |
| Frontend `.env.local` · `NEXT_PUBLIC_API_BASE_URL` | Public versioned API address. Never include credentials. Rebuild after changing it for production mode. |
| Test process · `PLAYWRIGHT_CHANNEL`, `EXPECT_DB_DOWN` | Optional installed browser channel such as chrome, and expected outage flag used by the recovery check. Neither changes application behaviour. |

Keep private values out of frontend configuration. Only the two blank-password example templates belong in Git. Avoid printing expanded Compose configuration in shared logs.

## Verification

The [test guide](docs/TESTING.md) covers backend and frontend commands, production build, live browser checks, outage simulation and recovery. The [decision register](docs/DECISIONS.md) separates installed versions from target pins.

## Reading guide

| To understand | Open |
|---|---|
| Scope and proof of coverage | [Project specification](docs/PROJECT_SPEC.md) · [Traceability matrix](docs/TRACEABILITY.md) |
| Data suitability and quality | [Dataset strategy](docs/DATASET_STRATEGY.md) · [Data dictionary](docs/DATA_DICTIONARY.md) |
| How records become results | [Architecture](docs/ARCHITECTURE.md) · [Schema](docs/DATABASE_SCHEMA.md) · [KPI definitions](docs/KPI_DEFINITIONS.md) |
| Interfaces and modelling | [API specification](docs/API_SPEC.md) · [ML strategy](docs/ML_STRATEGY.md) |
| Trade-offs and safeguards | [Decisions and versions](docs/DECISIONS.md) · [Security and privacy](docs/SECURITY_AND_PRIVACY.md) |
| What to build and check | [Roadmap](docs/ROADMAP.md) · [Testing](docs/TESTING.md) · [Demo plan](docs/DEMO_PLAN.md) |
| Rules for contributors | [Permanent instructions](AGENTS.md) |

The roadmap describes the intended sequence. The phase record describes work actually performed.

## Development workflow

Codex handles development, automated tests, regression checks and verification at each approved phase. Antigravity can investigate difficult issues earlier and conducts the comprehensive independent audit after integration and system testing, before deployment. Codex inspects Git read-only and reviews all proposed files. After technical verification and explicit approval, Codex supplies one PowerShell script with a reviewed path list. Only the user stages, reviews the staged diff, commits and pushes. Confirm the live commit and successful CI before authorizing another phase. Follow the [Git and QA rules](AGENTS.md) and disclose any incomplete checks or push failures.

## Customer intelligence

Customer analytics and RFM segmentation are implemented and verified on Windows. See the [customer protocol](docs/CUSTOMER_INTELLIGENCE.md), [evidence](docs/PHASE_09_REPORT.md) and [Windows checks](docs/TESTING.md#customer-verification). Manual publication has been approved; execution and matching remote CI remain pending.

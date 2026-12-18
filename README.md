# Chinar Intelligence

**AI-Powered Sales, Revenue, Inventory & Business Intelligence System for Restaurant & Catering Services**

Chinar Hospitality and Catering Services · Data Analytics Intern · Independent college review

**Phase 03 database implementation passed technical verification on Windows.** Manual Git publication and CI confirmation remain pending. See the [database report](docs/PHASE_03_REPORT.md), [physical schema](docs/DATABASE_SCHEMA.md) and [isolated test instructions](docs/TESTING.md#database-verification-on-windows). The first Alembic revision defines 37 scoped tables. The API does not run migrations at startup.

Phase 02 passed all 21 technical checks. The [completion report](docs/PHASE_02_REPORT.md) records the measured source profiles and simulation checks. Use the [dataset guide](data/README.md) for acquisition, reproduction and validation. The application still exposes only the Phase 01 health and readiness checks. No business records have been loaded. No production import or Phase 04 work has started.

The intended demonstration follows an import from source rows to a persisted change, a reconciled dashboard and a report. Public restaurant observations and simulated hospitality operations will always be labelled separately. Neither represents Chinar's records.

## Windows setup

Use a normal PowerShell terminal in the project root. The following commands require Python 3.12, Node 24 with npm, Git and Docker Desktop with its Linux engine running. Check `docker info` for a Server section. If the engine pipe is missing, open Docker Desktop from Start and wait for the engine to run. If startup fails, review Docker Desktop's diagnostics before changing system settings. Network access to PyPI, npm, Docker Hub and the Playwright browser distribution is required for a fresh install.

For a new checkout, run `git clone https://github.com/SwayamMandhani06/chinar-hospitality-intelligence.git` and enter the cloned directory **after this revision is published**. For this configured checkout, skip cloning and dependency installation. Use the [verification procedure](docs/TESTING.md) below. Stop on any failed command. Use the virtual environment directly without changing PowerShell execution policy.

~~~powershell
Set-Location D:\Projects\chinar-hospitality-intelligence
python --version
node --version
docker info
python -m venv .venv
python scripts\setup_env.py
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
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

For a normal session, start PostgreSQL with `docker compose -p chinar-intelligence -f compose.yaml up -d --wait postgres`. From the root start the API in one terminal and the web client in another.

~~~powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --app-dir backend --host 127.0.0.1 --port 8001 --no-access-log
~~~

~~~powershell
npm.cmd --prefix frontend run dev
~~~

Open [System status](http://127.0.0.1:3001), [development API docs](http://127.0.0.1:8001/docs), [health](http://127.0.0.1:8001/api/v1/health) or [readiness](http://127.0.0.1:8001/api/v1/ready). The UI checks both routes on load and on **Check again**. A database outage should leave liveness available. An unreachable backend leaves the database state unverified.

Use Ctrl+C in each server terminal. Run `docker compose -p chinar-intelligence -f compose.yaml stop postgres` to stop just this service and retain the named volume. For production-mode verification stop the dev server, run `npm.cmd --prefix frontend run build`, then `npm.cmd --prefix frontend run start`.

These loopback ports avoid existing host services on 5432, 8000 and 3000. For older checkouts, change only DB_PORT to 5433 and both CORS origins to port 3001 in the root `.env`. Set `NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8001/api/v1` in `frontend/.env.local`. Restart the API and rebuild the client. The setup helper preserves existing files. Check the development OpenAPI title is **Chinar Intelligence** if unexpected 404s recur.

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

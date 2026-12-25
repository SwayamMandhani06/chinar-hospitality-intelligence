# Architecture and data flow

The [Phase 10 dashboard](DASHBOARD.md) connects the existing loopback services through a client-only operator session. The Next app serves the protected workspace entry at / and the independent service probe at /status. All business queries go directly to FastAPI. The web server holds neither a bearer secret nor a database connection. The API continues to authorize, calculate and persist all results.

**Confirmed constraints** include validated input, PostgreSQL as authority, SQL and Python analytics, FastAPI interfaces, Next.js presentation, shared calculations, isolation, provenance and reproducibility. **Selected design for planning** is a modular monolith, one PostgreSQL instance and one web client. A local Python command can invoke the same services for large batches or training. No queue, separate warehouse or independently deployed model server is necessary for the proposed demonstration.

```mermaid
flowchart TD
    A["Public source release"] --> C["Scoped preview and validation"]
    B["Labelled simulation"] --> C
    C --> D{"Valid and confirmed?"}
    D -->|No| E["Errors and audit only"]
    D -->|Yes| F["Atomic PostgreSQL commit"]
    F --> G["Scoped SQL views"]
    G --> H["Python KPI service"]
    G --> I["Time-bounded model training"]
    I --> J["Versioned runs and predictions"]
    J --> K["FastAPI"]
    H --> K
    K --> L["Next.js and downloads"]
    H --> M["Scoped reporting snapshot"]
    M --> N["Power BI Desktop"]
```

## Phase 01 implementation boundary

The diagram above describes the target application. The initial foundation consisted of a Next.js status page, two FastAPI checks and a Compose definition for PostgreSQL 17. Next.js and Uvicorn run on the host. Compose manages only the database, so no application container dependency is necessary. The API creates a lazy SQLAlchemy engine in its lifespan and disposes it on shutdown. Only readiness touches PostgreSQL. The browser requests both checks independently and requires explicit response contracts. Rechecking replaces previous results. A failed API connection cannot establish database failure.

Next.js listens on loopback port 3001 and FastAPI on 8001. Compose maps 127.0.0.1:5433 to PostgreSQL port 5432 inside the container. A named volume keeps the database across Compose restarts. First boot provisions an application login without administrative powers. The owner password is separate. At the foundation checkpoint there were no hospitality migrations, imports, domain endpoints or models. The Windows outage test verified that FastAPI stayed live and readiness recovered after the checker restarted PostgreSQL. See [setup](../README.md) and [test evidence](PHASE_STATUS.md).

## Phase 03 persistence boundary

The [schema](DATABASE_SCHEMA.md) and Alembic revision add release metadata, import lineage, operational tables and independent daily observations. [Scoped sessions](../backend/app/database.py) wrap one explicit transaction. A bound transaction-local setting limits reads and writes by dataset and expires at commit or rollback. The API still runs only the two probes and does not create or upgrade any schema. Test provisioning uses an isolated database. Normal operation never needs a bootstrap or migration connection.

## Phase 04 local transaction

The [ETL package](../backend/app/etl) implements release checks, adapters, local dry runs, validated COPY spools, atomic insertion, audit, replay and post-load comparisons. Each promotion uses two connections, one for the locked transaction and one for durable attempt metadata. An advisory lock serializes writers before acquiring the row lock. Failure recording runs after rollback. A1 observations cannot enter the sales ledger. Later business APIs, HTTP preview tokens, reporting and interactive authorization remain design contracts.

The local command validates fresh input while holding its transaction lock. No cross-request token is issued or trusted. The multi-request protocol below describes the later API. See [operating limits and recovery](ETL.md).

## Responsibilities and boundaries

- The data registry assigns each immutable source release or simulation scenario its own dataset ID. Only the catalogue spans IDs and exposes authorized metadata. Each request, CLI operation, run, export and log context selects exactly one ID. Never infer it from the last user session.
- Use composite foreign keys including dataset ID, a non-owner runtime role, forced PostgreSQL row-level security on scoped tables and invoker-rights views. At transaction start set transaction-local scope from the authorized request. Missing context denies access. Never grant runtime BYPASSRLS. Test pooled connections with alternating scopes. The migration owner stays offline during normal use.
- Keep mutable business state normalized. Derive line, order, daily demand, stock ledger, event cost and customer views at named grains. Preaggregate one-to-many sides independently. Query ordinary views in one repeatable-read transaction per report. Measure before introducing materializations. Index dataset plus date, scoped natural keys and common joins.
- The SQL layer calculates contributions. A shared Python service handles filters, completeness, ratios, time series, reasons and deterministic comparisons. FastAPI owns validation and serialization. The web client requests results, formats and plots. It does not sum lines, recalculate ratios or invent gaps. Use no shared data cache initially. Discard late responses after scope changes.
- For Power BI, expose a small logical star through read-only reporting views or a scoped export. Date, outlet, segment and dish dimensions filter separate sales-line, daily stock, event and waste facts. Never join fact to fact. Supply precomputed KPI snapshots keyed by exact supported filter sets and revision for non-additive measures. Require one matching snapshot or show unavailable. Avoid a second set of DAX business formulas.

## Import protocol

1. Persist an attempt with source, principal, mapping version, ordered file hashes, dataset, base revision and time. Stream bounded input into isolated staging, outside the business transaction. Validate structure, typed values, reference order, grain, signs, cross-file totals and duplicates. Return a bounded preview, issue counts, row coordinates and a scoped expiring token bound to the validated manifest. A failed preview changes no facts.
2. On confirmation recheck actor, token, hashes and version. Lock the dataset row and serialize its writers. An already committed identical manifest returns the original receipt. An outdated preview otherwise requires revalidation. A unique business key with identical canonical content is a no-op, changed content is a conflict, and ambiguous identity blocks promotion. Detect duplicates within staged rows and against committed rows. Never collapse multiple legitimate lines by dish alone.
3. In one transaction write parents, children, any ledger effects, coverage, lineage, successful receipt, revision increment and model invalidation. Validate totals and conservation before commit. All-no-op replays record an audit outcome without incrementing the revision. A crash rolls back all business effects. Record failure in a separate transaction and recover abandoned attempts by checking the commit receipt before retrying.
4. Subsequent reads see the new committed revision. Refresh the frontend, flag old exports and model runs by revision, and regenerate reporting snapshots on request. Rerun training explicitly off the request path. Publish results as current only if the input revision still matches. A late training job remains historical.
5. Corrections use linked reversals or new effective versions with reasons. If historical stock valuation would change, reject backdating until deterministic replay from a known opening has been validated. Maintain original evidence for each past report via its immutable manifest and retained scoped snapshot. No promise of arbitrary historical database queries.

## Operational writes and reproducibility

Each command has a scoped idempotency key and payload hash. Use the same write lock, validation, audit, invalidation and revision rules as imports. Booking confirmation reserves stock without consuming it. A delivery creates one receipt movement per lot. Preparation posts issues and batch cost together. Serving links the batch to a fulfilled line, and discard creates exactly one stage-specific loss. Reject impossible transitions and unauthorized public-source edits.

Record source and mapping checksums, simulation configuration, timezone basis, metric version, cutoff, code revision and environment lock digest. Persist model inputs as a checksummed snapshot or reproducible manifest, and record actual run time separately from historical forecast origin. Prefer local persistent database volumes and tested logical restore. See [storage](DATABASE_SCHEMA.md), [interfaces](API_SPEC.md) and [decisions](DECISIONS.md).

## Operational API

The FastAPI factory registers service checks and scoped routers. [Access](../backend/app/access.py) validates the local credential and release allowlist before opening transaction-local scope. Registration lookup and the guarded repeatable-read session use the runtime role. The ETL guard checks principal, grant, active release fingerprint, PostgreSQL role and forced row policies. Sessions close on failure and success. [Resources](../backend/app/resources.py) builds typed projections and keyset queries from explicit field lists. [Imports](../backend/app/imports.py) delegates to the existing ETL pipeline. No runtime migration, source registration or model training occurs. See the [endpoint matrix](API_SPEC.md).

## Analytical read path

The [analytics router](../backend/app/analytics/router.py) reuses access and release metadata. A repeatable-read transaction binds each response and its comparison. [SQL](../backend/app/analytics/queries.py) collapses posted credits to line and qualified lines to ticket within group. A separate allocation query checks serving completeness and groups numerators by yield. Expenses, losses and adjustments use independent occurrence cohorts. [Metrics](../backend/app/analytics/metrics.py) combines exact sums with rational arithmetic, then serializes final measures at six decimal places. No new database, cache, migration or index.

## Operational reads and commands

The [operations package](../backend/app/operations/router.py) shares scoped snapshot reads, operator grants and Phase 06 ticket allocation. SQL groups movement by lot before pricing and dispositions by batch before joining. Only grouped results and calculation evidence reach the service. The [command transaction](../backend/app/operations/transaction.py) locks one B-work dataset with the same advisory lock as promotion and a row lock. It checks replay before stale revision, reconciles touched lot prefixes, appends one audit entry and advances revision atomically. Any exception rolls back the command. The change invalidates revision-bound reads. No cache, partition, parallel warehouse or new connection settings.

## Forecasting and model evaluation

The [forecast package](../backend/app/forecast/registry.py) runs inside the existing Python backend. The local [CLI](../scripts/forecasting.py) authenticates through the restricted database operator. It extracts single-release aggregates in a repeatable-read transaction, closes the snapshot before CPU work and then locks the release, rechecks the revision and appends both records atomically. There is no training in API requests or startup hooks.

The series module owns calendar validation and profiling. Extraction uses existing K03 expressions. Models construct causal inputs. Evaluation owns folds and scoring. Registry owns run identity, replay and persistence. Six [read routes](API_SPEC.md#forecast-reads) reuse scoped snapshots. Supply conversion calls existing recipe and replenishment services. No job queue, external model store, executable artifact or separate data warehouse. See [experiment boundaries](FORECASTING.md).

## Customer intelligence

The [customer module](../backend/app/customers/router.py) reads authorized PostgreSQL snapshots. An explicit local operator fit computes RFM and K-means outside the request path, then rechecks the revision under the existing release lock. [Design and lifecycle](CUSTOMER_INTELLIGENCE.md#api-and-storage).

## Phase 10 product redesign, authentication, and business workspace

- **Authentication & RBAC (`0006_workspace_auth`)**: Manual 64-character bearer token UI entry was removed and replaced with administrator login (`POST /api/v1/auth/login`, `GET /api/v1/auth/session`, `POST /api/v1/auth/logout`) backed by `admin_user` and `auth_session` tables in PostgreSQL with forced RLS. Passwords use salted `scrypt`, sessions issue `HttpOnly` `SameSite=Lax` cookies with per-session 64-hex CSRF tokens validated on state-changing requests (`X-CSRF-Token`), and failed logins enforce IP rate limiting plus per-account DB lockout. Roles (`administrator`, `manager`, `analyst`, `reviewer`) separate read, operational write, import, and export permissions server-side.
- **Unified Client Workspace (`B-chinar-513d6eeeaacf52`)**: `GET /api/v1/workspace` binds the frontend cleanly to the active writable 1-year hospitality workspace (`2025-12-01` through `2026-11-30`, inspired by 10 verified `chinarhospitality.com/dine-in` dishes plus 18 Kashmiri additions), without exposing dataset selectors (`A1`, `A2`, `B-small`, `B-full`, `B-work`) or `/status` in client-facing navigation. Public Mendeley benchmarks (`A1`, `A2`) and `B-full` evaluation provenance stay isolated in PostgreSQL and appear separately on the Settings provenance view.
- **Client UI, Visualizations, & Live Workbook Export**: Built with editorial typography (`Cormorant Garamond` + `Plus Jakarta Sans`), Warm Ivory light and Midnight Espresso dark themes, `Recharts` responsive visualizations, centralized Indian rupee formatting, full-height `Records` operational forms (sales orders, receipts, waste, catering, expenses, dishes, customers, suppliers, ingredients, CSV/XLSX expense imports), and reconciled live `.xlsx` export (`GET /api/v1/datasets/{id}/export/workbook`) with OWASP formula neutralization.
- **Business Reporting, PDF, Analytical CSV & Editable Power BI PBIP Project (Phase 11)**: PostgreSQL migration `0007_bi_reporting_views` adds 19 `WITH (security_invoker = true)` views (6 dimensions, 10 fact views, 1 reconciliation summary granted to `chinar_reader`; 2 private pseudonym/RFM views restricted to `chinar_app`). FastAPI exposes `/reports/preview`, multi-page `reportlab` PDF (`/reports/business`), full-scope allowlisted CSV exports (`/exports/{export_table}`), and checksummed Power BI `.zip` snapshots (`/reports/snapshot` containing the portable `SnapshotFolder` `.pbip` project + CSVs). `powerbi/Chinar_Hospitality_Analytics.pbip` delivers the complete PBIR `4.0` + TMDL `1567` project (`17` view tables, `25` relationships, `66` DAX measures covering `K01`–`K34`, `11` report pages, `149` visuals with in-canvas `pageNavigator` and `Back` navigation, Chinar theme), documented in [Power BI guide](POWER_BI_GUIDE.md) alongside the integrated frontend **Reports** screen.
- **Security Hardening & Query Performance (Phase 12)**: [access.py](../backend/app/access.py) enforces single-checkout `REPEATABLE READ` `storage.runtime()` sessions with `SET LOCAL jit=off`; [inventory.py](../backend/app/operations/inventory.py) eliminates `46×` nested-loop multiplication and disk sorts in `balances()` (`6.4s` -> `~0.5s`); [auth.py](../backend/app/auth.py), [main.py](../backend/app/main.py), [imports.py](../backend/app/imports.py), [workspace.py](../backend/app/workspace.py), and [next.config.ts](../frontend/next.config.ts) harden HTTPS/proxy cookies, session rotation, ZIP traversal bounds, and OWASP headers. See [Performance Benchmark](PERFORMANCE_BENCHMARK.md) and [Deployment & Backup Readiness](DEPLOYMENT_READINESS.md).

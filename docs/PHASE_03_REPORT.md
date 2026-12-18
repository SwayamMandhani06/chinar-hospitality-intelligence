# Phase 03 database implementation report

18 December 2026 · Chinar Intelligence · **PASS**

The physical design and automated checks are implemented. **All 28 technical criteria are satisfied.** The user's Windows PowerShell verification resolved the earlier connection blocker. Manual publication and remote CI require separate confirmation. No application data was loaded. No development database migration, downgrade, Git write, production ingestion, analytics, deployment or Phase 04 work occurred.

## Starting point and authority

The user authorized Phase 03 only and assigned all future staging, commits and pushes to the user. The user reports successful Phase 02 publication checks. This checkout started clean on main at feaf94a37d4ece1f77856915d304067f1a3ee192, subject Add hospitality datasets and reconciliation checks. Cached origin/main matched. The configured origin is https://github.com/SwayamMandhani06/chinar-hospitality-intelligence.git. Live lookup failed DNS. No new CI result confirmed. Earlier phase results are historical.

Reviewed AGENTS, README, the project specification, phase history, roadmap, traceability, architecture, database, dictionary, data strategy, KPI, API, ML, testing, decisions, security and Phase 02 report before implementation. Inspected backend settings, engine, probes, Alembic scaffold, test coverage, Compose, bootstrap SQL, CI, manifests, profiles, generator, validation rules and actual CSV headers. No migration files existed. No dependency, simulator, Compose, environment or frontend changes were necessary.

Windows · Python 3.12.10 · pip 25.0.1 · SQLAlchemy 2.0.45 · Alembic 1.17.2 · psycopg and psycopg-binary 3.3.2 · pytest 8.4.2 · Ruff 0.14.10 · Node 24.18.0 · npm 11.16.0 · Next 16.3.4 · Vitest 3.2.7 · Playwright 1.64.1 · Compose v5.8.1 · Git 2.55.0.windows.3. PostgreSQL 17 is the configured target. The restricted shell could not read the live version. The user subsequently confirmed PostgreSQL 17.12 (Debian 17.12-1.pgdg13+1).

## Data review and storage decisions

Both simulated inventories were rechecked from disk with Python hashlib, the ordered CSV contract and counts of data lines. All 54 headers, hashes and row counts matched. Small B-a8c70231b2443961 has 11,205 rows and 619,719 bytes. Full B-503be444d015d7d5 spans 731 days in 2024–25 with 1,984,539 rows and 123,697,093 bytes. It includes 3 outlets, 64 dishes, 104 ingredients, 3,000 customers, 18 suppliers, 66,268 tickets, 153,608 lines, 371 events, 1,149,776 movements and 21,584 incidents. Existing validation reports have no critical errors. Full generation and full database loading were omitted.

[Source mappings](DATA_DICTIONARY.md#physical-source-mapping) cover every generated CSV, A1's five acquired files, A2's single file and the release metadata. [Phase 02 evidence](PHASE_02_REPORT.md) records 169,946 repeated A1 item occurrences beyond first copies, 185,234 headers without items and 497,836 unmatched item rows. Preserve duplicates and leading zeros. Withhold unresolved A1 financial and status semantics. Retain original coordinates without staff fields. A2 stores seven observed products by date, preserves genuine zeros, excludes supplied predictors and totals and leaves five unknown dates absent. Neither public source gets an assumed currency or timezone.

### Final inventory

| Group | Count | Tables |
|---|---:|---|
| Registry, control and evidence | 8 | dataset, dataset_access, import_batch, source_file, source_row, issue, command, audit_entry |
| Reference and recipe | 9 | outlet, unit, category, dish, ingredient, supplier, customer, recipe, recipe_part |
| Service and demand | 6 | coverage, sales_order, order_line, refund, daily_demand, rejected |
| Catering, production and charges | 6 | event, event_menu, reservation, prep_batch, serving, expense |
| Procurement, stock and losses | 8 | stock_policy, purchase, purchase_line, stock_lot, movement, adjustment, waste, closing_control |

The [schema and ER diagrams](DATABASE_SCHEMA.md) include the complete column inventory, FK contexts, direction rules, index rationale, date handling and deferred invariants. The [frozen DDL](../backend/alembic/versions/0001_hospitality.sql) has 37 primary keys, 146 foreign keys, 67 unique constraints, 154 checks and 17 explicit indexes including partial uniqueness. These are source counts. The host catalog test confirmed the expected table set, named constraints, indexes and forced row policies.

SQLAlchemy 2 typed mappings share a single Base. Foreign keys include the release. Scoped transactions bind one dataset using set_config with transaction-local lifetime. Forced policies deny unmatched records. The [security model](SECURITY_AND_PRIVACY.md) separates a limited migration login, runtime and reader. Owner and grant provisioning are outside API startup. The service must still authorize every principal. Database scope does not prove end-user security.

Ticket lines hold historical prices, discounts, tax and cost basis. Money uses NUMERIC(20,6), stock quantities NUMERIC(24,9). B paise and milli-paise are converted exactly at ingestion. Fractional waste evidence remains integer numerator and denominator. Refunds reference original lines. Completed catering bills require a delivered event at the matching outlet and date. Multiple bills can coexist. Quotes are excluded. Lot-backed signed postings alone determine raw stock. Unique source keys, intake and issue guards, exclusive waste paths and a separate closing control protect the accounting grain.

Later services must validate source semantics and excess precision before storage, cap cumulative refunds, reconcile totals and coverage, lock revisions, check chronology, reconcile reservations, batch disposition, expiry and stock balances, and validate every correction. One-line B purchases expand to a document and a line. Lots represent receipts. No transfer, conversion, model output or additional financial structures were created without a supported use. No KPI change.

## Verification record

Use the repository venv for python. Commands are from the project root unless marked backend. The [Windows procedure](TESTING.md#database-verification-on-windows) runs the live checks and regressions together. The following table records the original restricted-shell checks. The successful host evidence below supersedes the connection-related blockers.

| Command or review | Observed result |
|---|---|
| git status -sb, git remote -v, git log -4 --oneline --decorate, git rev-parse HEAD | Clean entry, expected history. git ls-remote origin refs/heads/main failed with DNS resolution error. |
| docker compose config --quiet | Exit 0. Port remains 127.0.0.1:5433. docker compose ps postgres failed with Docker Desktop Linux engine pipe access denied. |
| python -m pip check, backend | Exit 0. No broken requirements. |
| python -m ruff check . ../scripts, backend | Final exit 0. Corrected import order and long lines in new code without suppressions. |
| python -m alembic heads, backend | Exit 0. Only 0001_hospitality, parent base. |
| python -m alembic upgrade head --sql and python -m alembic downgrade head:base --sql, backend | Both complete renders exited 0. An initial preview closed the downgrade pipe early. Rerendered the entire output and checked reverse order in pytest. No database commands executed by these renders. |
| python -m pytest tests/test_schema.py -q --tb=short, backend | Exit 0. Two passed. Compared compiled PostgreSQL table and index statements with the actual migration, policy presence, named constraints, scoped FK targets and reverse drop order. Blank scope rejected. |
| python -m pytest -q tests/test_datasets.py, backend | Exit 0. 41 passed in 8.47 s. No public download. |
| python -m pytest -q -m "not integration", backend | Final exit 0. 63 passed including the dataset and schema suites, 36 deselected, no skips, 11.34 s. Existing Starlette HTTPX deprecation warning. |
| python -m pytest --collect-only -q, backend | 99 collected. Includes 35 new live cases and the existing readiness check. Collection is not execution. |
| python -m pytest backend/tests/test_postgres.py -q --tb=short | Exit 1. One failure, readiness 503. |
| python -m pytest -q tests/test_storage.py -x --tb=short, backend | Exit 1. One setup error, psycopg connection timeout before provisioning. Stopped at first error. Later additions were collected only. No live constraint, upgrade, downgrade, drift, permission or persistence results. |
| npm.cmd --prefix frontend run lint, run typecheck, run test, run build | All exit 0. Six unit tests passed, production build produced three static pages including framework output. |
| Chrome with PLAYWRIGHT_CHANNEL=chrome and scripts.check_stack.server for Uvicorn and the built Next client, then check(True) | Exit 0. One real Playwright unavailable-state test passed in 8.8 s. Health 200, readiness 503, retry checked. Temporary processes closed. Healthy Chrome and live recovery unverified here. No outage induced. |

### Live verification and performance

Run the following in Windows PowerShell with Docker Desktop running and ports 8001 and 3001 free.

~~~powershell
Set-Location 'D:\Projects\chinar-hospitality-intelligence'
.\scripts\verify_database.ps1
~~~

The [script](../scripts/verify_database.ps1) stops on failures. It runs the whole backend suite with output visible, exercises the existing development login for readiness and provisions an isolated test database with generated credentials. The [fixture](../backend/tests/disposable.py) limits provisioning to the configured local service. The [storage suite](../backend/tests/test_storage.py) upgrades from an empty baseline, checks drift, downgrades only that disposable database, upgrades and checks again. It inspects the catalog, seeds fictional records, tests rejected writes by SQLSTATE, verifies role limits and transaction cleanup, and prints the execution plan. Preserve the sanitized output for review. The [separate installation instructions](TESTING.md#applying-the-schema-separately) are unnecessary for this verification.

### Successful Windows host verification

The user supplied the complete Windows PowerShell 5.1 transcript for the script on 18 December 2026. Every verification command reported exit 0. These are user-executed host results reviewed against the existing test implementations, with the original restricted-shell failures retained above.

| Check | Host result |
|---|---|
| Compose config, up --wait and ps | Exit 0. postgres:17 healthy, 127.0.0.1:5433 |
| PostgreSQL version | 17.12 (Debian 17.12-1.pgdg13+1) |
| pip check, CI Ruff command, Alembic heads | Exit 0. No broken requirements, lint clean, one head |
| Full pytest with live output | Exit 0. 99 passed in 13.36 seconds, one existing Starlette HTTPX warning, zero skips or failures. Includes all 36 integration cases |
| Disposable migration cycle | Fresh upgrade, downgrade to base and re-upgrade succeeded. Both Alembic check calls found no new upgrade operations |
| PostgreSQL behavior | Catalog, cross-dataset rejection, pool reuse and role limits, valid fixtures, decimal and date round trips, multiple event bills, negative SQLSTATE cases and rollback passed |
| Frontend lint, types, tests and build | Exit 0 for each. Six Vitest tests passed, production build succeeded |
| Live Chrome verify-only | Exit 0. Frontend, health and readiness HTTP 200. One test passed in 2.5 seconds |
| Git whitespace checks and status | Exit 0. Expected 15 modified and 13 new files, no staged changes |

The recovery retry messages in pytest came from mocked recovery unit tests. The host browser check used verify-only and did not induce a live outage. The pytest deprecation warning remains non-blocking without changing dependency pins.

### Measured ledger query

EXPLAIN (ANALYZE, BUFFERS) on the disposable database with 5,004 synthetic postings returned 25 rows. The server used ix_movement_history with dataset, outlet, ingredient and timestamp conditions. The one-time filter checked transaction-local scope. The plan reported 7 shared buffer hits, 0.236 ms planning and 0.040 ms execution; the Limit actual time was 0.021–0.027 ms. This is one warm synthetic query, with no production-scale throughput or latency claim. Defer full ingestion, write overhead, index size and representative load measurement to authorized later phases. No partitioning decision is justified by row counts alone.

### Files and review

- Modified AGENTS.md, README.md, .github/workflows/ci.yml, backend/alembic/env.py and backend/app/database.py. CI preserves the Compose service, existing regression suite, browser and recovery checks. It adds offline SQL rendering and emits test output for the disposable database checks.
- Added backend/app/models/{__init__,base,registry,operations,sales,inventory}.py and backend/alembic/versions/0001_hospitality.py with its SQL companion.
- Added backend/tests/disposable.py, backend/tests/test_schema.py, backend/tests/test_storage.py and scripts/verify_database.ps1.
- Modified docs/{ARCHITECTURE,DATABASE_SCHEMA,DATASET_STRATEGY,DATA_DICTIONARY,DECISIONS,PHASE_STATUS,ROADMAP,SECURITY_AND_PRIVACY,TESTING,TRACEABILITY}.md and added this report. [Traceability](TRACEABILITY.md) moves C01, I07 and N03 to Partial. N01, N02 and N05–N09 remain Partial. No new business requirement was closed.
- Compose file SHA-256 ddd5f655ae76541b44b12907c6b6311b784fbf8b4f8daca249d2ff8b4a41374e. DDL SHA-256 14a211e42873cbd7c3c7c0909f103cc42cd966d6eeb54b5f79f9af04867b220b.

### Candidate and privacy checks

Read-only Git review found 15 modified and 13 untracked paths, with an empty staged diff. Both git diff --check and git diff --cached --check exited 0. A separate Python scan covered untracked whitespace, UTF-8, local links, Markdown tables, 37 physical definitions, 27 B mappings and 63 requirement IDs. An initial link check flagged this report before it was written. The completed documentation resolved that reference.

The 84 tracked or non-ignored candidate files and 20 compiled browser scripts contained no matching local password values. A pattern scan flagged an existing negative CORS credential fixture and two large simulated issue and receipt totals. Manual inspection confirmed these matches are test inputs or aggregate evidence. No real credentials or confidential rows identified. Git ignore checks covered private environment files, raw and generated datasets, working profiles, packages, caches and build output. This limited review does not replace staged review or the mandatory independent audit.

## Acceptance checklist

All 28 technical criteria are satisfied by the implementation, restricted-shell checks and successful Windows host verification. Publication and remote CI are separate gates.

| # | Criterion | Evidence or gap |
|---|---|---|
| 1 | Manual Git workflow | Documented in AGENTS and contributor guides |
| 2 | Actual source review | Both scenario inventories and public profiles checked |
| 3 | Field mappings | Dictionary and physical type inventory |
| 4 | Physical schema | Passed, all expected tables created on PostgreSQL 17.12 |
| 5 | Model fidelity | Passed, offline SQL match and both live comparisons |
| 6 | Provenance | Defined registry, lineage, issue and audit structures |
| 7 | Relational isolation | Passed, composite references and forced policies tested |
| 8 | Cross-dataset rejection | Passed SQLSTATE and pooled scope tests |
| 9 | Primary and foreign keys | Passed offline FK targets and live catalog |
| 10 | Unique and check constraints | Passed named constraints and rejection cases |
| 11 | Financial and quantity precision | Passed exact decimal, quantity and temporal round trips |
| 12 | Public limitations | Nullable fields, coverage and quarantine contract |
| 13 | Inventory traceability | Defined lot, batch, source and reversal paths |
| 14 | Catering and waste | Defined billing and exclusive loss relationships |
| 15 | Indexes | Passed live index catalog and bounded index scan |
| 16 | Upgrade | Passed fresh PostgreSQL 17.12 upgrade |
| 17 | Downgrade and re-upgrade | Passed disposable downgrade and re-upgrade |
| 18 | Metadata consistency | Passed offline match and both live Alembic checks |
| 19 | Valid fixtures | Passed representative fixture commit and retrieval |
| 20 | Invalid fixtures | Passed negative SQLSTATE cases |
| 21 | Transactions | Passed pool cleanup and rollback |
| 22 | Permissions | Passed live role assertions |
| 23 | New tests | Passed all 37 new cases including 35 live cases |
| 24 | Regression | Passed full 99-test backend suite, web unit tests and healthy browser |
| 25 | CI | Configured, remote execution unconfirmed |
| 26 | Documentation | Updated phase evidence, decisions, mapping and requirement status |
| 27 | Publication safety | Local scan and path review only. Staged review belongs to the user after approval |
| 28 | Scope | No import pipeline, full load or later-phase functionality |

## Handoff

Proposed subject **Add database models and migrations**. No files staged, committed or pushed. Technical verification passed. Explicit publication approval, user publication and remote CI remain separate gates. Supply a reviewed PowerShell publication script only after technical verification and explicit approval. Stop here. No Phase 04 authorization or independent audit.

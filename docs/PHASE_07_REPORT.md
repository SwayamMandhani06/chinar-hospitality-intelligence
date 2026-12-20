# Phase 07 verification record

19 to 20 December 2026 · Chinar Hospitality Intelligence

**Technical PASS on Windows, 20 December 2026.** The final full run completed sequential reconciliation, concurrent reads and benchmarks. Earlier failures below are retained for comparison. The user explicitly approved Phase 07 technical acceptance and manual publication on 20 December 2026. Publication and remote CI are still pending.

## Starting point and authorization

The initial tree was clean on main at e35fd0555afa3ddcace18a1fb03e73acc613c5c8, Add sales and profitability analytics. The configured origin matches the designated GitHub repository. The user confirmed the previous publication and passing Actions and explicitly authorized this phase and the separate writable workspace. The GitHub CLI could not connect to api.github.com. The cached branch is insufficient to verify the remote independently.

Reviewed AGENTS, README, the roadmap and status, project, KPI, API, schema, dictionary, ETL, security, testing, dataset and ML contracts, decisions, traceability and prior reports. Checked models, simulation and mapping, forced scope, grants, promotion, existing sales and expense queries, integration fixtures, workflow and Windows scripts. The key conflict was between immutable releases and write requirements. The approved resolution is a fifth opt-in B-work scope.

[Phase 06](PHASE_06_REPORT.md) recorded PostgreSQL 17.12, 216 backend tests before the extra diagnostic case, six frontend tests, Chrome, four sequential and eight concurrent successful overview calls on rerun, financial controls, public restrictions, 60 timed HTTP responses, 59 SQL plans, 228 local links and 47 criteria. The first 503 remains unexplained. Watch full overview latency, temporary disk use and concurrency. Local timings never establish production capacity. No pool or timeout increases. The existing Starlette warning remains.

Before the Windows rerun, the previous host recorded active reference imports at revision 1 in chinar_dev with 12,115 B-small, 2,113,354 B-full, 1,123,846 A1 and 5,328 A2 canonical rows. These counts are historical. Docker Desktop denied named-pipe access and a direct TCP probe to 127.0.0.1 port 5433 timed out. Neither the current registry, migration, import history nor these counts could be rechecked here. No development data was reset, edited or reimported. The later Windows run below supersedes this initial environment check.

## What is implemented

The [KPI implementation matrix](OPERATIONS.md) covers the ledger, dates, units, expiry, costing, event contribution, per-guest economics, cohort denominators and recommendations. See [all nine operational GETs](API_SPEC.md#operational-intelligence) and [15 command operations](API_SPEC.md#simulation-commands). OpenAPI 0.7.0 has 69 paths, 71 operations and 142 component schemas. The [architecture](ARCHITECTURE.md#operational-reads-and-commands) reuses the existing snapshot and financial path.

The [new migration](DATABASE_SCHEMA.md#revision-0003_operations) is a permissions and revision change only. Its offline SQL was generated with the prior migrations intact. The migration permits commands and revisions beyond 1 only for the pinned B-work ID. The schema test checks that ID against the derived catalogue, excludes all four registered references and verifies the emitted restrictions on every fact table. The derived release passed local validation and mapping of 11,205 source rows. Only an explicitly authorized B-work operator can issue commands. A transaction serializes requests, checks base revision and command identity, validates stock, records affected keys and advances revision once. The new disposable test covers role enforcement, duplicate replay, changed-key conflicts, rollback, simultaneous writers and protected references. The Windows rerun passed this disposable test.

The workspace uses the final B-small business date and a 23:59 simulation posting time, with a real audit timestamp. This deliberately limits new physical and billing activity to the existing coverage. Future plans may be entered but cannot be fulfilled beyond the calendar. New recipes cannot overlap existing open versions. Only classified shrinkage adjustments are offered. The simulation has no transfer, ingredient category, density conversion, raw event attribution, independent rejected-event state, approval date, advance payment or supplier score. Unavailable inputs stay explicit. Unfinished event dispositions suppress final contribution. No external notifications, automatic purchasing, trained forecasts, customer features, dashboard or Power BI work.

## Independently replayed evidence

**Simulated source CSV results only.** Both manifest inventories passed. The independent [source calculator](../scripts/operations_reference.py) streams postings by lot, checks order and nonnegative prefixes, compares all terminal controls, accumulates daily values, reconciles batch issues and dispositions and extends bill lines and posted credits. Raw postings and waste details pair one to one. Prepared losses consume portions only. The Windows comparisons below cover the inventory, catering, waste and financial checks in the host verifier. Amounts are INR. Rounded components may differ from an exact aggregate by a final decimal place.

| Source control | B-small, 1–28 Jan 2024 | B-full, 2024–25 |
|---|---:|---:|
| Movement postings | 5,543 | 1,149,776 |
| Outlet–ingredient balances | 104 | 312 |
| Negative terminal balances | 0 | 0 |
| Closing lot value | 9,746.298860 | 39,336.040980 |
| Purchase cost, fully received reference orders | 86,590.057800 | 12,204,553.461160 |
| Matched purchase orders and receipts | 910 | 128,815 |
| Stockout-rejected dish requests | 29 | 659 |
| Batches reconciled | 659 | 153,608 |
| Events / delivered / cancelled | 5 / 5 / 0 | 371 / 332 / 39 |
| Delivered attendance | 309 | 21,906 |
| Catering revenue | 114,583.500000 | 8,967,897.000000 |
| Served food | 39,399.698900 | 3,118,672.363045 |
| Event prepared waste | 0 | 1,283.106925 |
| Direct expense | 5,281 | 363,154 |
| Total direct cost | 44,680.698900 | 3,483,109.469970 |
| Event contribution | 69,902.801100 | 5,484,787.530030 |
| Revenue per guest | 370.820388 | 409.380855 |
| Direct cost per guest | 144.597731 | 159.002532 |
| Contribution per guest | 226.222657 | 250.378322 |
| Raw incidents / cost | 222 / 22,010.627200 | 16,257 / 826,712.767090 |
| Prepared incidents / cost | 21 / 929.109655 | 5,327 / 228,657.227793 |
| Combined loss K13 | 22,939.736855 | 1,055,369.994883 |
| Operating profit K10 | 25,700.629060 | 13,381,110.663820 |

The separate Phase 06 CSV controls reproduced K10 and segment revenue. Phase 06 reported the same amounts from the previous persisted run. No cross-profile sum was used. The operational script compares each profile to its own HTTP results and checks the Phase 06 overview again.

### Worked controls

- B-full outlet 1, ingredient 1, grams. Opening intake 1,080 + receipts 1,092,240 − restaurant issues 444,240 − event issues 647,910 − raw loss 171 = 999 at 31 December 2025. The same position closed at 990 on 11 January 2024. Closing lot value is INR 131.118750.
- The last 28 ordinary days used 21,600 g. Mean 771.428571429 g/day, one lead day and 360 g safety give a point of 1,131.428571429 g. All 999 g remain eligible through lead, with no open supply or future reservations at the terminal close. Low stock is true. Estimated coverage is 1.295 days. Review days are missing. **Only with a one-day scenario assumption**, target 1,902.857142857 g implies a 903.857142857 g gap, rounded up to three 360 g packs. No order was placed.
- B-full event 2, outlet 2, service 12 January 2024. The 11 January plan calls for 5,940 g of ingredient 1. At close 1,067 g were eligible and no other confirmed quantity competed. Estimated shortage 4,873 g. B-small event 1 at outlet 1 needed 6,840 g against 1,080 g on 12 January, a 5,760 g gap. Planned demand agrees with the separate reservation records. Neither comparison promises fulfilment or credits a future receipt.
- Waste evidence comprises 102 and 1,179 distinct outlet, stage, material, segment, reason and unit groups respectively. No mixed physical total is reported. A whole-release query has no earlier equal window for a review. Narrower complete windows can qualify. The priority rule requires a recurring reason and higher cost. See [reading the figures](OPERATIONS.md#reading-the-figures).
- Every matched source PO arrived in one day and by its due date. This is a simulator convention, so these records cannot distinguish supplier reliability. The rejected rows identify dishes only. No missing ingredient or lost revenue is inferred. Expired stock accounted for 192 raw incidents in B-small and 14,341 in B-full. No causal or financial savings inference follows from incident counts.

## Verification log

From the designated root with the local virtual environment. Python 3.12.10, FastAPI 0.141.1, SQLAlchemy 2.0.45, Psycopg 3.3.2, Alembic 1.17.2, Ruff 0.14.10, pytest 8.4.2, Node 24.18.0, Next 16.3.4. Windows PowerShell 5.1.26100.10248 ran the source procedure. The configured host ports remain 5433, 8001 and 3001.

| Check | Actual outcome |
|---|---|
| docker compose config --quiet | Passed. Docker service inspection denied by the local pipe |
| python -m pip check | Exit 0 |
| From backend, python -m alembic heads and python -m alembic upgrade head --sql | Exit 0, 0003_operations. Offline DDL only |
| From backend, python -m ruff check . ../scripts | Exit 0 after formatting and correcting initial lint findings |
| python -m pytest -q --collect-only | 241 cases, including 24 new cases |
| python -m pytest -q tests/test_operations.py --tb=short | Initially 22 passed and one failed. Duplicate waste-rate fields were replaced with an explicit projection. Rerun 23 passed |
| python -m pytest -q --tb=short -k "not integration or test_public_fixture_validation" | Exit 0, 193 passed, 48 deselected, zero skipped or failed, one existing deprecation warning. Includes all 23 new local tests. Subsets are not added |
| Command handler diagnostic | An isolated, temporary in-memory SQLite fixture exercised 17 handler calls through receipt, preparation, booking, waste, serving and refund. Assertions on closing quantity, cost, reservations and delivery passed. It did not exercise PostgreSQL, migration policies or concurrent HTTP and is excluded from pytest counts |
| npm.cmd --prefix frontend run lint, typecheck, test and build | Each exited 0, six tests passed. No frontend changes |
| powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\\scripts\\verify_operations.ps1 -Full -SourceOnly | Exit 0. Both source controls above passed |
| Git whitespace checks | Both exit 0, index empty. CRLF conversion warnings do not constitute a test failure |
| Documentation and working-set inspection | 271 local link targets resolved. Reviewed all 49 changed or new paths and 11 ignored samples. No credential-pattern hits or unexpected data artifacts in the proposed set |
| Current live database, HTTP, Chrome and performance | Blocked in the restricted environment. No new live timings or measured throughput |

[Run the consolidated Windows procedure](TESTING.md#operational-verification). The existing pipeline runs the new [disposable PostgreSQL test](../backend/tests/test_operations_db.py) and requires it in CI. The [host verifier](../scripts/verify_operations.py) checks promotion status and alternative releases, confirms scoped dynamic results separately, and tests concurrent overview, stock, events and waste. It captures failed status and sanitized request IDs. Each of eleven operational benchmarks has one warm-up and five measured requests, including grouped plans, buffer and temporary blocks and index use. The final Windows measurements appear below. Five samples do not support a tail latency or capacity claim. Further independent review is still mandatory after Phase 12.

### Windows regression and correction

The first Windows run of `verify_operations.ps1 -Full -InitializeWorkspace` found a healthy PostgreSQL 17.12 and chinar_dev at 0002_observations. Compose, pip, Ruff and head discovery passed. Pytest stopped at the revision probe in test_live_operations after 171 passes, one failure and one Starlette warning in 39.67 s, exit 1. The test used a disposable database. The script stopped before the development migration and B-work initialization.

The first version of 0003 matched a fixed list of four release IDs. Public test releases use fixture-A1 and fixture-A2, so the trigger allowed a revision change outside that list. The corrected migration closes all scopes after initial promotion except B-work. Its command inserts and linked facts must use the next revision. Storage constraint tests now exercise seed writes before promotion and promote only the command fixture inside a rolled-back savepoint. The direct probes check SQLSTATE 23514 for a blocked revision and 42501 for a command or late seed insert. They also check the unchanged revision and empty command history.

Offline migration generation, Ruff and 25 focused schema and operation cases passed after the correction. The selected regression suite again passed 193 cases with 48 deselected and one warning. The local attempt to run `python -m pytest -q --tb=short -x tests/test_operations_db.py::test_live_operations` exited 1 on a connection timeout before disposable database creation. A Windows rerun of the full command is required. The live correction, remaining regressions and initialization are unverified.

### Windows rerun and inventory timeout

The second full run with InitializeWorkspace passed 241 backend tests in 98.77 s with one existing warning. Fresh migration, downgrade, re-upgrade, Alembic comparisons, six frontend tests and Chrome passed. PostgreSQL 17.12 reached 0003_operations. The four reference scopes retained the recorded canonical counts, one committed import each and revision 1. B-work-a8c70231b2443961 initialized at revision 1. The earlier immutability failure is resolved.

The first persistent B-work inventory request returned HTTP 503 in 10,122.1 ms with movements_57014_statement_timeout. The verifier exited 1 before persistent reconciliation, mixed load and benchmarks. No execution plan was captured for that request. The revised SQL follows reversal_of directly and joins batches and lots on scoped keys, removing a redundant movement join. The observed cause is a statement timeout. The performance effect of this change is unverified. No timeout or pool changes. The verifier compares initial workspace inventory with B-small at revision 1 and prints estimated plan nodes on a failed movement query. After the query change, Ruff passed and the selected backend command above exited 0 with 194 passes, 48 deselected and one warning in 63.19 s, including the new scoped join regression. Rerun verify_operations.ps1 with -Full only. Do not initialize again.

### 20 December 2026 inventory plan review

The Windows -Full rerun passed 242 backend tests with one existing warning in 150.14 s, six frontend tests and Chrome. The earlier join change did not resolve the persistent timeout. At revision 1 B-work returned 503 in 10,084 ms (movements_57014_statement_timeout, request 6a2cb33bb14a4db5b466c08f569aea87). The estimated plan showed a stock_lot scan outside the movement aggregate in a nested loop and single-row estimates throughout. This permits repeated aggregation. Actual loop counts were unavailable on timeout.

The revised query materializes only grouped lot totals within each statement. Scope, dates, arithmetic, RLS and the 10-second timeout are unchanged. After a successful workspace HTTP response the verifier replays the scoped balance SELECT with EXPLAIN ANALYZE and checks that the per_lot producer executes once. Initial results must still match B-small. A failed request gets estimated-plan diagnostics only.

Ruff and the selected backend regression command exited 0 with 195 passes, 48 deselections and one existing warning in 20.25 s. The new diagnostic test uses a synthetic plan. The restricted session ran python -m scripts.verify_operations --full and exited 1 at the initial PostgreSQL connection timeout. The Windows -Full rerun, persistent reconciliation, mixed calls and benchmarks remain open.

### 20 December 2026 mixed-load failure

The next Windows -Full run passed 243 backend tests with one warning in 171.03 s, six frontend tests and Chrome. The four reference revisions and B-work remained at 1. B-work returned HTTP 200 in 4.283221 s. A separate EXPLAIN ANALYZE took 6,594.162 ms with one estimated lot, 1,014 actual lots and one aggregation. All 104 inventory positions matched B-small. The zero-time plan messages during pytest are synthetic diagnostic cases.

Persistent B-small and B-full checks passed for 104 and 312 inventory positions, historical balances, movement, turnover, expiry, reorder, supplier, catering, waste and financial comparisons. Waste incidents were 243 and 21,584. Waste costs were INR 22,939.736855 and INR 1,055,369.994883. A1 and A2 restrictions passed.

Seven of eight mixed requests returned 200. B-full waste analysis failed after 1,611.2 ms with HTTP 503 and movements_53100_shared_memory (request 6930a3f10d85499a968c71ae2edabdc4). The verifier exited 1 before benchmarking. The failure identifies shared-memory pressure during the movement query. No failing plan established the specific allocation responsible.

The shared movement SQL now resolves original rows by scoped key only for reversals and omits the preparation join for raw waste rates. A disposable SQL fixture checks signed reversals and reused identifiers in both projections. Request concurrency, timeouts, pool and container configuration are unchanged. Repeat -Full without initialization to verify the new SQL, reconciliation, concurrent reads and remaining plans.

After the projection change, Ruff passed and the selected backend suite exited 0 with 196 passes, 48 deselected and one warning in 60.23 s. Live PostgreSQL coverage of this change remains pending.

### 20 December 2026 sequential waste timeout

The next Windows -Full verification passed 244 backend tests with one warning in 82.23 s, six frontend tests and Chrome. B-work inventory returned 200 in 315.948 ms and the separate plan took 219.599 ms with one aggregate execution. All 104 opening positions matched. B-small reconciled, A1/A2 restrictions passed and B-full inventory reconciled 312 positions. B-full waste analysis failed during sequential reconciliation after 10,443.6 ms with HTTP 503, movements_57014_statement_timeout and request 71322e5fc48e43308e7fa06fbb0115c8. Exit 1 preceded mixed load and benchmarks. The earlier shared-memory failure remains unverified under concurrency.

The revised SQL filters movement timestamps and eligible kinds, groups signed values by scope, period, outlet, ingredient and original kind, then joins unit labels. A new disposable fixture covers prior-period reversals, excluded receipt corrections and the exclusive end for total and weekly rates. The host verifier prints a sanitized estimated plan for a failed raw-rate query without re-executing it. No change to timeouts or capacity. Ruff initially flagged one long line. After correction Ruff and the selected pytest command exited 0 with 198 passes, 48 deselected and one existing warning in 17.86 s. Live execution of the new SQL and fixture requires the Windows -Full rerun.

### Final Windows verification on 20 December 2026

The supplied Windows PowerShell transcript for `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\verify_operations.ps1 -Full` reached the successful completion marker. The wrapper checks exit codes and stops on errors. This run used Python 3.12.10 on Windows AMD64, PostgreSQL 17.12 and migration 0003_operations. No repeat initialization. Compose health, pip, Ruff, fresh migration, downgrade, re-upgrade, both Alembic comparisons, frontend lint, type checking, production build, live stack and both Git whitespace checks passed. The backend passed 246 tests in 53.01 seconds with one existing Starlette TestClient deprecation warning. Six frontend tests and one Chrome test passed. Git reported line-ending normalization warnings.

The four reference receipts and canonical counts matched the baseline at revision 1. The disposable command suite passed, including the reversal window and isolation tests. Persistent B-work stayed at revision 1 and matched all 104 B-small positions. HTTP took 254.672 ms. The independent B-work plan took 193.41 ms, estimated one lot, produced 1,014 and aggregated once. The zero-time synthetic plan messages during pytest are excluded.

B-small and B-full reconciled 104 and 312 positions, historical closes, turnover, reorder and purchasing controls. Event totals, selected plans and results, and cross-endpoint financial comparisons passed. Simulated waste matched 243 incidents and INR 22,939.736855 on B-small and 21,584 incidents and INR 1,055,369.994883 on B-full. A1 and A2 rejected unsupported operational requests. The latest run cleared both the sequential timeout and mixed shared-memory failure without changing timeouts, worker count, pool or Docker configuration.

All eight requests in the four-worker mixed run returned HTTP 200.

| Profile | Inventory ms | Events ms | Waste ms | Overview ms |
|---|---:|---:|---:|---:|
| B-small | 56.45 | 38.91 | 92.07 | 59.15 |
| B-full | 3864.39 | 243.11 | 1600.40 | 692.96 |

Each B-full case had one warm-up followed by five measured HTTP 200 responses. The 55 measurements exclude warm-ups. The 38 benchmark SQL plans exclude the separate B-work plan.

| B-full case | Rows | Bytes | Median ms | Range ms |
|---|---:|---:|---:|---|
| Current inventory | 312 | 195098 | 3597.561 | 3556.555 to 3640.012 |
| Inventory on 11 January 2024 | 312 | 177095 | 874.708 | 832.659 to 879.585 |
| Monthly movements, outlet 1 and ingredient 1 | 80 | 18262 | 75.406 | 70.124 to 76.079 |
| Reorder with one review day | 312 | 162167 | 3714.852 | 3662.722 to 3878.481 |
| Stockouts | 171 | 19743 | 28.225 | 21.686 to 32.562 |
| Purchases | 312 | 117969 | 298.616 | 289.369 to 325.513 |
| Event summary | 24 | 11006 | 163.303 | 146.12 to 185.05 |
| Event 2 result | 1 | 1974 | 51.127 | 49.45 to 51.762 |
| Event 2 plan on 11 January 2024 | 24 | 9308 | 156.207 | 149.891 to 158.881 |
| Waste analysis | 1179 | 380813 | 1440.834 | 1404.641 to 1588.338 |
| Weekly waste, outlet 1, final 28 days | 211 | 283516 | 234.375 | 229.357 to 241.788 |

Nine benchmark plans reported temporary block I/O. The current inventory plan read 27,037 temporary blocks and wrote 28,259. Monitor inventory and reorder latency, temporary space and the B-work planner underestimate under sustained load. This local sample establishes neither production capacity nor tail latency. The earlier Phase 06 overview 503 remains unexplained. The approved API and database scope has passed. The prior failures cleared in the final run. Their permanent resolution under all workloads is unproven. Broader downstream deliverables, independent review, publication and remote CI remain separate.

## Acceptance checklist

All 57 entries are accounted for in the approved Phase 07 scope. Evidence describes implemented behavior, verified restrictions and bounded limitations. Rows 21, 23, 24, 33, 38 and 43 include capability or evidence limits. Rows 49 and 50 establish local sample performance only. Row 53 awaits remote CI. Frontend integration, production verification and downstream requirements remain open.

| # | Criterion | Requirements | Evidence or open gate |
|---:|---|---|---|
| 1 | KPI definitions | C01–E04 G03 G04 | Reviewed against contract v1 |
| 2 | KPI matrix | C01–E04 | Documented with inherited scope rules |
| 3 | Persistent development state | I07 N06 | Four receipts and B-work revision 1 verified |
| 4 | Modular services | N04 N09 | Implemented and imported |
| 5 | Filter validation | A02 N03 | Invalid filters, absent keys and unauthorized scopes tested |
| 6 | Authoritative ledger | C03 | Ledger replay and both persistent comparisons passed |
| 7 | Current stock | C03 | Current balances matched both profiles and workspace seed |
| 8 | Historical balances | C03 | Historical positions matched both profiles |
| 9 | Opening and closing conservation | C02 C03 | Opening and closing controls passed for both profiles |
| 10 | Unit compatibility | C04 N05 | Disposable composite key checks passed |
| 11 | Quantity precision | N05 | Local exact fractions and scale rejection passed |
| 12 | Movements | C03 | Posting totals matched both reference profiles |
| 13 | Consumption | C03 E01 | Issue quantities verified against reference controls |
| 14 | Inventory value | C06 | Lot value comparisons passed |
| 15 | Unknown costs | C06 E03 | Null propagation tested locally |
| 16 | Low stock | C05 | Low-stock comparisons passed |
| 17 | Reorder calculation | C05 | Pack and target comparisons passed |
| 18 | Missing policy | C05 | Lead, safety, supply, pack and review cases passed |
| 19 | Days of stock | C05 | Source and API controls passed |
| 20 | Turnover | C06 | Both profile comparisons passed |
| 21 | Stockouts | C03 H01 | Dish-level reasons and counts matched. No ingredient attribution |
| 22 | Procurement | C02 | Independent spend computed. Disposable partial receipt passed |
| 23 | Supplier metrics | C02 | Recorded dates checked for both profiles. No supplier scoring |
| 24 | Expiry | C07 | Missing, expired and usable cases tested |
| 25 | Catering summary | D01 | Catering summaries reconciled |
| 26 | Event status and dates | D01 | Local state tests passed. Disposable transitions passed |
| 27 | Segment revenue | B03 D02 | Segment revenue checked against independent reference |
| 28 | Revenue once | D02 | Event totals and catering segment revenue reconciled |
| 29 | Direct attribution | D02 G04 | Direct costs checked for selected events |
| 30 | Contribution | D02 | Sample event contribution checked |
| 31 | Per guest | D03 | Per-guest comparisons passed |
| 32 | Recipe plan | C04 D04 | Selected recipe plans checked |
| 33 | Missing recipes and units | C04 | Incomplete and ambiguous inputs tested |
| 34 | Shortages | D04 | Sample shortage and reservation checks passed |
| 35 | No plan mutation | D04 | Read-only plan checked against stock and reservation controls. Disposable revision assertions passed |
| 36 | Waste quantities | E02 E03 | Both sets of loss groups matched |
| 37 | Waste costs | E03 | Loss amounts matched both references |
| 38 | Reason and trends | E03 | Grouped reason comparisons passed. Trend coverage remains limited |
| 39 | Waste rates | E03 | Raw and prepared controls, reversal window and mixed requests passed |
| 40 | Raw posted once | E02 | Source linkage passed. Disposable stock delta passed |
| 41 | No prepared deduction | E01 E02 | Source conservation passed. Disposable stock conservation passed |
| 42 | No financial duplication | G03 G04 | K10 and K13 comparisons passed |
| 43 | Transparent reviews | E04 A03 | Recurring and missing evidence tests passed |
| 44 | Public restrictions | I01 N02 | A1 and A2 HTTP restrictions passed |
| 45 | Isolation and authorization | N03 N07 | Corrected reference denials and concurrent writes passed in disposable PostgreSQL |
| 46 | Independent reconciliation | C03 D02 E03 | Both persisted profiles reconciled on final run |
| 47 | Cross-endpoint consistency | A01 G04 | Sales, waste and event comparisons passed on final run |
| 48 | Dynamic command behavior | C01–E04 I08 | Disposable command lifecycle and rollback passed |
| 49 | Full SQL plans | N08 | 38 B-full benchmark plans plus one B-work plan. Temporary I/O recorded |
| 50 | HTTP and concurrency | N03 N08 | 8/8 mixed HTTP 200 and 55 successful timed responses |
| 51 | OpenAPI and types | N09 | Generated and checked locally |
| 52 | Regression suite | N08 | Windows passed 246 backend, six frontend and one Chrome test |
| 53 | CI coverage | N08 | Workflow includes required integration case. Remote execution pending |
| 54 | Windows reproduction | N06 | Full run reached successful completion without reinitialization |
| 55 | Documentation and traceability | N01 N09 | Updated with open gates |
| 56 | Restricted material | N07 | Working set reviewed. Staged review belongs to manual publication |
| 57 | Phase boundary | N01 | Phase 07 only |

## File and publication review

Final documentation review resolved 275 local link targets and checked 57 numbered criteria. Ruff and both Git whitespace checks passed. No credential-pattern matches or staged files were found. The reviewed tree has 26 modified and 23 new files. The following inventory groups files by directory.

- Repository root and CI — README.md and .github/workflows/ci.yml.
- backend/app — access.py, config.py, main.py, imports.py, resources.py, analytics/queries.py, etl/source.py and etl/storage.py.
- backend/app/operations — __init__.py, catering.py, commands.py, common.py, fulfilment.py, inventory.py, planning.py, postings.py, procurement.py, replenishment.py, router.py, schemas.py, transaction.py, waste.py and writes.py.
- backend/alembic/versions — 0003_operations.py. Prior migrations unchanged.
- backend/tests — test_schema.py, test_storage.py, test_operations.py and test_operations_db.py.
- scripts — api_data.py, verify_database.ps1, operations_reference.py, verify_operations.py and verify_operations.ps1.
- docs — API_SPEC.md, ARCHITECTURE.md, DATABASE_SCHEMA.md, DATASET_STRATEGY.md, DATA_DICTIONARY.md, DECISIONS.md, KPI_DEFINITIONS.md, ML_STRATEGY.md, PHASE_STATUS.md, SECURITY_AND_PRIVACY.md, TESTING.md, TRACEABILITY.md, OPERATIONS.md and PHASE_07_REPORT.md.

Read-only review retains main at the starting hash. No staged paths. Keep raw and generated data, uploads, credentials, logs, caches, environments, browser artifacts and build outputs excluded. The user alone publishes after successful verification and approval. Proposed subject is **Add inventory catering and waste analytics**. [Actions](https://github.com/SwayamMandhani06/chinar-hospitality-intelligence/actions) remains a separate gate. The approved manual publication script is supplied separately. No Phase 08 work.

## Final publication review and follow-up

The approved local operator model is a single identifiable runtime database principal, with an explicitly enabled release and a configured bearer digest. It is not an individual multi-user identity system. The B-work scope preserves the pinned B-small input identity and seed lineage. The four reference scopes cannot accept operational commands or advance after initial promotion. Forced RLS, scoped keys and the restrictive migration apply to every reference, including B-full. The disposable PostgreSQL tests exercise reference denial on the public fixtures and B-small, and the final host verifies all four stored reference revisions.

The shared write router rejects anonymous access and out-of-scope releases. The command lock and revision checks serialize competing writes. Same-key replay returns the existing command result; changed payloads and conflicting revisions fail. Audit records contain the runtime principal, timestamp, command ID, revision, action, request ID, affected keys and business date. Requests are hashed and raw secrets and bodies are excluded from audit metadata. Failed commands roll back. Disposable results demonstrate workspace-only stock and analytical deltas, reservation-only plans, prepared waste without a second ingredient deduction, over-allocation rejection and replay. The persisted development workspace was only read during final verification. No forecast is created or stored. A future forecast must match the current scoped revision; changes make older artifacts stale.

The final review retains the 49 paths and the Windows verification results because runtime, tests and schema were unchanged after that successful run. The exact CI Ruff command and Git whitespace checks are repeated for publication. The script verifies the reviewed base and live remote, stages the explicit set only after validation and requires confirmation after displaying the staged diff. User publication and successful Actions on that exact commit remain required.

- **Phase 10:** integrate revision-aware, explicitly labelled workspace controls, operator-only forms, safe loading and failure states. Measure real dashboard requests and assess the inventory and reorder query plans before proposing targeted improvements. Keep reorder guidance deterministic and explain assumptions. Retain scope and revision on refresh; avoid duplicate submission.
- **Phase 12:** repeat full reconciliation, security and isolation checks, concurrent writes and mixed reads, failure and recovery, representative sustained load and resource observations. Track temporary block I/O, inventory and reorder latency, planner estimates and intermittent 503s. Establish measurable capacity under specified hardware and workloads before production claims. Only adjust configuration or SQL after evidence supports it and verify regressions. Recheck revision-bound forecast invalidation when Phase 08 exists. Independent Antigravity review remains required afterwards before deployment.

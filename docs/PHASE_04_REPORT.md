# Phase 04 · Ingestion and data validation

18 December 2026 · Chinar Intelligence · **TECHNICAL PASS — 34/34; publication approved, pending manual Git**

All four pinned releases completed isolated PostgreSQL imports and exact replays on Linux and Windows. All 1,984,539 full simulation records passed financial and operational reconciliation. Public source A1 has partial item coverage; its monetary fields cannot support a revenue total. The initial Linux verdict was 32/34. The supplied Windows PowerShell transcript, exit code 0 and four exported JSON reports resolve criteria 28 and 30. On 18 December 2026 the user approved all 34 technical criteria and manual publication. The Windows verification database was disposable; no permanent development-data load is claimed. Remote CI remains unverified for Phase 04. No Phase 05 work.

## Starting point and method

The user authorized Phase 04 after reporting Phase 03 publication. The development drive was unavailable in this environment. Git transport failed certificate validation. GitHub's published main archive identified commit 8af196d1f8e174468924eb8530e1c8a7d97968c3. [Foundation run 6](https://github.com/SwayamMandhani06/chinar-hospitality-intelligence/actions/runs/50334798387) succeeded for that exact base. No claim about uncommitted Windows changes is possible from an archive.

Reviewed the working agreement, README, phase status, roadmap, specifications, traceability, data contracts, security and test procedures, Phase 02–03 evidence, acquisition and simulation code, actual source headers, frozen DDL, models, grants, roles, session scoping, existing tests, CI and Windows scripts. Revision 0001 defines 37 tables with forced RLS. Neither sales_order nor order_line can express unclassified A1 evidence without assuming an order status or dish. [Revision 0002](DATABASE_SCHEMA.md#revision-0002_observations) adds only two private evidence tables. No earlier migration or simulation code changed.

Six approved publisher files were downloaded through the Mendeley file links and checked using the original acquisition module in local-file mode. The direct Python downloader received HTTP 403. No other publisher files were used. The snapshot excluded both generated profiles. Each was reproduced once for the scale run using the default seed and dates. All 54 CSVs matched their respective published inventories. Separate generated test fixtures are temporary. The simulated figures below are fictional. Neither public source describes Chinar.

## Pipeline and permissions

[Operator guide](ETL.md) covers commands, limits, exact duplicate policy, issue codes and retry steps. [Field mappings](DATA_DICTIONARY.md#physical-source-mapping) and [public evidence mapping](DATA_DICTIONARY.md#implemented-public-evidence-mapping) describe conversions. The local CLI uses bounded spools, the Phase 02 validator, source adapters, transaction-local temporary tables, constrained set-based writes and independent reconciliation. The owner registers metadata and the operator grant. Imports use a separate limited login with TEMP. The runtime verifies forced policies and sets a transaction-local dataset scope. No RLS bypass or disabled constraints.

Dry runs have no database effects. Import revalidates the selected immutable release and records a durable attempt before changing business rows. Ready, committing and committed states occur inside the publication transaction. Revision, outcome, audit and business facts become visible together. A failed transaction leaves a separate failure record. A disconnected process can leave previewing until the next locked attempt. A new manifest or conflicting version cannot replace an existing scope. A replay adds attempt metadata only. The active analytical input key includes release, revision, manifest and mapping version. No model or analytical artifact is created.

## Coverage and dispositions

Counts refer to records after the header. Accepted and quarantined are exclusive. A row may have multiple issue codes. Warning and error columns count issues. Source files, attempts and audit entries are excluded from fact counts.

| Release | ID | Read | Accepted | Quarantined | Rejected | Confirmed duplicates | Warnings | Errors |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B-small | B-a8c70231b2443961 | 11,205 | 11,205 | 0 | 0 | 0 | 0 | 0 |
| B-full | B-503be444d015d7d5 | 1,984,539 | 1,984,539 | 0 | 0 | 0 | 0 | 0 |
| A1 | bfkvybtpj6.2 | 1,624,999 | 1,123,836 | 501,163 | 0 | 0 | 546,183 | 502,521 |
| A2 | xv5kp6mxv7.1 | 760 | 760 | 0 | 0 | 0 | 0 | 0 |

B-small spans 1–28 January 2024. B-full covers 731 days in 2024 and 2025. Both profiles have one release-level warning about unmet demand in addition to the row-level counts. The rejected table contains 29 small and 659 full simulated unmet requests, separate from ETL rejections. A rejected request in the simulation is valid operational evidence. It creates neither a bill nor a movement.

### A1 · Sandwich Analytics Part II, version 2

[Trent Spaulding, Hayden X. Laws, Veronika W. Davenport, Edgar E. Hassler and Joseph A. Cazier, Mendeley Data](https://doi.org/10.17632/bfkvybtpj6.2), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Selected, minimized and normalized for structural analysis. No original records redistributed.

The 575,507 unique headers cover 357 dates from 1 April 2012 to 24 March 2013 and 10 stores. Of these, 390,273 link to at least one original item and 185,234 have none. All header arithmetic passed. Eleven pairs of clocks are out of order. The nominal sum of item totals differs from the header subtotal on 190,075 linked receipts. No inference of an overnight service, return posting, customer, currency, complete ticket or actual cost.

The 1,048,575 item positions contain 169,957 repeated receipt and menu pairs beyond the first and 169,946 identical parsed occurrences. A receipt can contain multiple equal lines. There is no stable per-line event ID to prove duplication. A separate scan counted 122,250 repeated occurrences among accepted items and 47,696 among quarantined ones. All retained individual coordinates. The position count is consistent with a spreadsheet limit, but truncation is unproven.

Only 548,329 item observations met the exact linkage and amount policy. Among 500,246 withheld items, 497,836 lacked exact menu codes and 4,666 had negative or inconsistent extensions, with 2,256 in both groups. A further 560 menu rows, 279 ingredient rows and 78 recipe links retain coordinates and diagnostic codes without creating master records. No A1 sales orders or revenue were inferred. Coverage is partial. The 917 withheld reference records include rows with warnings alone. Unproven classification and yield prevent their use in recipes or stock.

| Diagnostic | Occurrences |
| --- | --- |
| ambiguous_amount | 4,666 |
| clock_order | 11 |
| invalid_recipe_input | 1 |
| no_items | 185,234 |
| possible_repeat | 169,946 |
| subtotal_difference | 190,075 |
| unknown_yield | 78 |
| unresolved_menu | 497,836 |
| unresolved_recipe | 18 |
| unverified_classification | 839 |

### A2 · Restaurant Sales Data with Features, version 1

[Fabian Taigel, Mendeley Data](https://doi.org/10.17632/xv5kp6mxv7.1), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Reshaped from daily totals and product columns into product-days. From 4 October 2013 to 7 November 2015, A2 supplied 760 observed dates, 5,320 product-days, 95,429 servings and 56 observed zero product counts. No duplicate dates. Gaps were 25 December 2013 and 24, 25, 26 and 31 December 2014. No zero fill, weather assumptions, lag construction, scaling or training. Supplied predictors could encode future outcomes.

## Persisted table counts

These counts were taken inside each successful first transaction and rechecked after reopening the pool and replaying. Each release then had two attempts, two audit entries and twice the file metadata. Revision stayed 1. All other counts were unchanged. A single source purchase produces two rows. Each A1 store contributes one outlet, and accepted receipts and items each supply one observation. A2 has one site, seven product definitions and seven observations per input day.

| Table | B-small | B-full | A1 | A2 |
| --- | --- | --- | --- | --- |
| adjustment | 6 | 609 | 0 | 0 |
| audit_entry | 1 | 1 | 1 | 1 |
| category | 8 | 8 | 0 | 0 |
| closing_control | 104 | 312 | 0 | 0 |
| command | 0 | 0 | 0 | 0 |
| coverage | 28 | 2,193 | 0 | 0 |
| customer | 80 | 3,000 | 0 | 0 |
| daily_demand | 0 | 0 | 0 | 5,320 |
| dataset | 1 | 1 | 1 | 1 |
| dataset_access | 1 | 1 | 1 | 1 |
| dish | 64 | 64 | 0 | 7 |
| event | 5 | 371 | 0 | 0 |
| event_menu | 20 | 1,484 | 0 | 0 |
| expense | 89 | 6,899 | 0 | 0 |
| import_batch | 1 | 1 | 1 | 1 |
| ingredient | 104 | 104 | 0 | 0 |
| issue | 0 | 0 | 1,048,704 | 0 |
| item_observation | 0 | 0 | 548,329 | 0 |
| movement | 5,543 | 1,149,776 | 0 | 0 |
| order_line | 659 | 153,608 | 0 | 0 |
| outlet | 1 | 3 | 10 | 1 |
| prep_batch | 659 | 153,608 | 0 | 0 |
| purchase | 910 | 128,815 | 0 | 0 |
| purchase_line | 910 | 128,815 | 0 | 0 |
| receipt_observation | 0 | 0 | 575,507 | 0 |
| recipe | 64 | 64 | 0 | 0 |
| recipe_part | 384 | 384 | 0 | 0 |
| refund | 12 | 2,755 | 0 | 0 |
| rejected | 29 | 659 | 0 | 0 |
| reservation | 120 | 8,904 | 0 | 0 |
| sales_order | 290 | 66,268 | 0 | 0 |
| serving | 659 | 153,608 | 0 | 0 |
| source_file | 27 | 27 | 5 | 1 |
| source_row | 11,205 | 1,984,539 | 1,624,999 | 760 |
| stock_lot | 1,014 | 129,127 | 0 | 0 |
| stock_policy | 104 | 312 | 0 | 0 |
| supplier | 4 | 18 | 0 | 0 |
| unit | 2 | 2 | 0 | 0 |
| waste | 243 | 21,584 | 0 | 0 |

## Reconciliation

Every source-to-target projection was compared by multiset difference and cardinality, including relationship IDs, monetary and quantity fields, dates and provenance. The following full-window simulation checks also compared PostgreSQL aggregates against independently replayed source values. Public revenue and operating costs are unavailable.

| Financial control, INR | B-small | B-full |
| --- | --- | --- |
| gross | 227,185.00 | 35,407,660.00 |
| discount | 14,898.25 | 1,395,805.75 |
| tax | 10,614.69 | 1,700,650.52 |
| refunds | 1,320.87 | 335,950.69 |
| net | 210,965.88 | 33,675,903.56 |
| expenses | 91,561.00 | 8,078,994.00 |

Ticket and line controls matched. Revenue excludes tax and subtracts posted credits once. The validator checked credit chronology and cumulative limits, exact historical line prices, lot rates, preparation costs and integer waste fractions. The database checked arithmetic and per-ticket extensions. Direct expenses are already included in the expense total.

The full run covered 371 bookings with 332 delivered and 39 cancelled. Service-date, outlet, customer, booking, decision, menu and attendance checks passed. A separate source aggregation found 21,906 actual guests and INR 363,154 in direct transport expense. Each delivered event had one completed bill and one direct charge. Quotes do not enter billed sales. The small profile covered five deliveries, 309 guests and INR 5,281 in transport.

All intake, issue, loss and adjustment postings kept their lot lineage. SQL checked chronological prefixes by lot and closing quantities by policy. Additional source sums below separate grams and millilitres. Issue and loss columns are signed. No transfer data exists.

| Profile | Unit | Opening | Received | Issued | Raw loss | Adjustment | Closing |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Small | g | 62,424 | 417,696 | -362,753 | -79,164 | -62 | 38,141 |
| Small | mL | 3,408 | 33,356 | -34,067 | -1,165 | 0 | 1,532 |
| Full | g | 187,272 | 54,949,580 | -52,153,728 | -2,825,171 | -5,855 | 152,098 |
| Full | mL | 10,224 | 6,060,408 | -5,976,651 | -81,028 | -366 | 12,587 |

| Value control, milli-paise | B-small | B-full |
| --- | --- | --- |
| opening | 1,686,049,200 | 5,058,147,600 |
| receipt | 8,659,005,780 | 1,220,455,346,116 |
| issue | 7,167,193,509 | 1,138,744,750,223 |
| raw | 2,201,062,720 | 82,671,276,709 |
| adjustment | 2,168,865 | 163,862,686 |
| closing | 974,629,886 | 3,933,604,098 |

Value controls are positive magnitudes. Closing equals opening plus receipts less issues, raw losses and shrinkage. The full profile contains 16,257 raw incidents and 5,327 prepared discards. Small contains 222 and 21 respectively. A raw incident matches one posting and unit. Prepared losses use the batch cost fraction, and served plus discarded portions equal prepared output. No second stock deduction, refund restock or double billing.

## Performance on the verification machine

Linux x86-64, AMD EPYC 9V74 reported by the virtual host, 9 available logical CPUs, about 9.7 GiB reported RAM, Python 3.12.16, PostgreSQL 17.12 on loopback, SQLAlchemy 2.0.45 and Psycopg 3.3.2. PostgreSQL ran from a temporary local binary distribution with SCRAM authentication. This was a shared test machine with concurrent tasks. No Windows timing guarantee.

Times are seconds. Extraction measures file access and fingerprint verification. Validation covers the B accounting replay or public structural pass. Transformation includes decoding, semantic public checks, row mapping, spooling and a second integrity check. Loading includes temporary COPY and constrained insertion. Reconciliation includes typed comparisons and database checks. Total includes locks, durable attempt, commit and cleanup. Registration, subsequent replay, workload queries and test provisioning are separate.

| Scope | Extract | Validate | Transform | Load | Reconcile | Total | Source rows/s |
| --- | --- | --- | --- | --- | --- | --- | --- |
| B-small | 0.003 | 0.089 | 0.257 | 1.297 | 0.197 | 1.918 | 5,840.9 |
| B-full | 0.111 | 23.311 | 53.528 | 244.552 | 25.839 | 347.881 | 5,704.6 |
| A1 | 0.155 | 5.521 | 59.480 | 141.555 | 15.183 | 222.005 | 7,319.6 |
| A2 | 0.006 | 0.035 | 0.117 | 0.529 | 0.178 | 0.907 | 837.7 |

| Scope | Database bytes during reconciliation | Process peak KiB | Replay batch seconds |
| --- | --- | --- | --- |
| B-small | 27,039,411 | 89,744 | 0.022529 |
| B-full | 2,945,930,931 | 272,736 | 0.159925 |
| A1 | 3,919,902,387 | 400,872 | 0.166300 |
| A2 | 3,370,213,903 | 400,872 | 0.040062 |

Database size is pg_database_size at reconciliation in load order, including earlier scopes and indexes. These samples precede commit and can include temporary staging files pending removal. The smaller A2 sample after A1 is consistent with released temporary storage. Differences between samples are unsuitable for estimating per-release storage. Linux peak resident memory is the Python process high-water mark through that import. It excludes the server. Local work files and write-ahead logs require extra space.

### Full simulation query workload

The owner refreshed statistics on the five relevant tables. The runtime used the normal planner and forced scope. [Query text](../backend/app/etl/performance.py) selects actual non-null references and bounded histories. Times are milliseconds. Hits and reads are shared buffers at the root node. The reproduction script retains full JSON plans locally.

| Query | Plan and indexes | Rows | Plan ms | Execute ms | Hits | Reads |
| --- | --- | --- | --- | --- | --- | --- |
| inventory | Limit → Index Scan ix_movement_history | 25 | 0.186 | 0.657 | 20 | 4 |
| orders | Limit → Index Scan uq_sales_order_dataset_id_outlet_id_business_date_ticket_key | 100 | 0.133 | 1.21 | 1 | 8 |
| lines | Index Scan uq_order_line_dataset_id_order_id_line_key | 1 | 0.106 | 0.023 | 4 | 0 |
| customer | Limit → Index Scan ix_order_customer | 22 | 0.107 | 0.366 | 6 | 19 |
| menu | Limit → Index Only Scan ix_line_dish | 25 | 0.105 | 0.155 | 21 | 3 |
| events | Limit → Index Scan ix_event_service | 25 | 0.434 | 0.051 | 2 | 2 |
| batch | Seq Scan | 1 | 0.397 | 0.173 | 1 | 0 |

The inventory plan used ix_movement_history for 25 postings in 0.657 ms, compared with 0.040 ms for the earlier Windows fixture on a different machine. The slowest measured query was the 100-order sample at 1.210 ms. The 244.55 s spent loading B-full accounted for about 70% of import time. Each query was measured once after loading. A sequential scan can be appropriate for very small tables. The Phase 03 synthetic run had only 5,004 movements. This experiment used 1,149,776. Neither measurement justifies claims about all future analytics. No new performance indexes were added. A separate A1 issue summary after replay was still running at a 35.8-second sample and subsequently completed. It grouped 1,048,704 diagnostics across the full source. It is outside the import timer and remains a candidate for profiling.

The earlier run reached the whole-ledger checks but slowed substantially. A diagnostic EXPLAIN with existing small-profile statistics and a previously unseen release showed nested loops with materialized inner scans for servings and waste. The exact stalled plan was unavailable. The revised code temporarily discourages nested loops only for whole-release reconciliation and restores the prior setting. Normal workload plans use default settings. PostgreSQL also logged frequent checkpoints during bulk writes. Row provenance, multi-index movement inserts and integrity checks have real write costs. No global tuning, reduced durability or disabled integrity checks were used.

## Failure and recovery evidence

- Five additional database tests deliberately changed expenses, reassigned direct charges to overhead, altered closing quantities, increased raw waste or corrupted a prepared loss fraction after source validation. Each failed reconciliation and left revision 0, zero source rows and zero movements.
- Failure injected just before movement insertion rolled back the previously inserted source rows and orders. The attempt remained failed. An abandoned preview was marked interrupted on the next locked retry. Two concurrent writers produced a commit and replay. Reconnecting and independently reconciling matched the original financial and stock controls.
- The earlier slow scale process was interrupted during reconciliation. A read-only check after restarting that scratch cluster under the runtime role found B-full at revision 0, previewing, with zero source rows, sales orders and movements. B-small still had its committed and replayed attempts, revision 1, 11,205 source rows, 290 orders and 5,543 movements. The measured rerun used a fresh disposable database. Failed runs contribute no throughput results.
- Parallel test releases retained distinct observations. Missing scope hid rows after connection reuse. A reader could not import. A changed public file after success produced an invalid attempt and left all 14 fixture observations intact. The driver reopened its pool before each real replay and compared counts and simulated totals.
- The scale process started before the final batch timestamp correction. It stamped the success receipt inside the transaction just before final control queries. The elapsed times above use the independent timer through commit and include all checks. The final code stamps success only after reconciliation. The full backend rerun asserted the in-progress status during reconciliation, final timestamp ordering and the returned audit count. No source mappings, load queries or controls changed. The subsequent Windows full-scale run passed with the final receipt sequence.
- The original CLI trial used a separate scratch chinar_dev on loopback. It upgraded from 0001 to 0002 with no drift, registered B-small as owner, imported through chinar_app, reconciled, retrieved history and issues and replayed with zero inserted business rows. No connection was made to the user's development volume.

## Regression and reproduction

Use [the consolidated Windows command](ETL.md#verify-without-changing-development-data), [exact CLI commands](ETL.md#operator-cli) and [standalone scale command](TESTING.md#local-etl-verification). The full run requires the approved originals and both profiles. The ordinary CI job generates only test fixtures. Run the host command once, retain the final exit status and inspect the aggregate JSON. Do not share secrets, raw files or unreviewed database logs.

| Check | Observed result |
|---|---|
| Initial suite | 99 backend tests passed before edits |
| Final backend | From backend, python -m pip check and python -m ruff check . ../scripts both exited 0. python -m pytest -q --capture=tee-sys --tb=short exited 0 with 141 passed in 27.33 s, no skips and one existing Starlette HTTPX deprecation warning. The 42 ETL cases (35 offline and seven live PostgreSQL) are included. |
| Migration | python -m alembic heads returned 0002_observations as the only head. Offline upgrade SQL, model comparison, fresh upgrade, downgrade to base, re-upgrade and both live drift checks passed. |
| Frontend | Node 24.24.0, npm ci, lint, typecheck, six unit tests and the Next.js production build passed. No web sources changed. |
| Browser | Live Chromium Playwright against the built web client and API returned 200 on health and readiness. One test passed in 2.6 s. The Docker stop and recovery cycle was not repeated. |
| Intake | Paired CSV and XLSX fixtures, value and date errors, duplicate days, invalid headers, changed bytes, workbook restrictions and CLI exits passed. Also read a separate workbook created with openpyxl 3.1.5. |
| CI configuration | The existing job installs requirements-etl.txt, checks CLI startup and includes the ETL suite in its existing pytest invocation. No new remote run was triggered. |
| Host checks | No Docker executable, Windows drive or PowerShell 5.1 in the Linux environment. PowerShell syntax parsed without errors. These were initially unavailable on Linux; the supplied Windows run subsequently passed Compose, native execution and Git checks (see below). |

Initial environment issues included unreachable Git transport, restricted direct source downloads, process-local loopback and an incomplete Chromium launcher. Published archives, official file downloads, a test database in the same execution session and a local Chromium binary enabled the successful checks. An initial reader-denial test returned a database permission error. Checking the private grant before querying fixed the diagnostic. All reported pass counts exclude failed attempts.

## Successful Windows host verification

The user supplied the Windows PowerShell 5.1 transcript and the four aggregate JSON reports exported from data/profiles/etl-*/. Windows AMD64, Python 3.12.10 and PostgreSQL 17.12 were verified. The full script returned exit 0. Manifest inspection, Compose configuration and healthy service, pip check, exact CI Ruff command, 141 backend tests (61.42 s, one existing non-blocking Starlette TestClient/httpx deprecation warning), fresh migration/downgrade/re-upgrade and both Alembic comparisons, ESLint, TypeScript, six frontend tests, production build, HTTP 200 health/readiness, live Chrome (one test), and both Git whitespace checks passed. No outage cycle was repeated.

| Release | Read | Accepted | Quarantined | Total seconds | Rows/s | Load seconds | Database bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B-small | 11,205 | 11,205 | 0 | 4.036 | 2,776 | 1.532 | 27,047,603 |
| B-full | 1,984,539 | 1,984,539 | 0 | 1239.051 | 1,602 | 984.089 | 2,945,971,891 |
| A1 | 1,624,999 | 1,123,836 | 501,163 | 391.638 | 4,149 | 146.593 | 3,919,861,427 |
| A2 | 760 | 760 | 0 | 1.283 | 593 | 0.401 | 3,370,172,943 |

All four releases committed at revision 1 and replayed with zero inserted canonical records; all scoped dataset counts remained one. Persisted business/source counts before and after replay match except expected audit, attempt and file metadata. Windows persisted counts, financial totals and inventory value controls match the earlier tables. The 3,621,503 source records across distinct releases comprise 3,120,340 accepted and 501,163 quarantined, not unique business transactions. A1 records 1,048,704 diagnostic occurrences (546,183 warnings and 502,521 errors), which can overlap; 575,507 receipt and 548,329 item observations are canonical evidence, not revenue facts. The 659 full and 29 small simulated rejected business requests are accepted operational facts, not ETL rejections. A2 retains 760 observed dates and 5,320 product observations with five gaps and 56 zeros. Both simulations reconcile the financial and inventory tables above; full net sales INR 33,675,903.56 and closing value 3,933,604,098 milli-paise. These are simulated, not Chinar financial records. All four releases were tested in a disposable database.

The Windows full load took 1,239.051 s versus 347.881 s on the earlier Linux machine; loading accounts for approximately 79% of Windows elapsed import time. The workload is not a production throughput guarantee. Database sizes are cumulative samples, not individual release sizes. Windows peak memory was not recorded.

### Windows full simulation query plans

| Query | Access method / index | Rows | Planning ms | Execution ms | Execution shared hits / reads | Planning shared hits / reads |
| --- | --- | ---: | ---: | ---: | --- | --- |
| inventory | Index Scan ix_movement_history | 25 | 0.187 | 0.709 | 20 / 4 | 30 / 0 |
| orders | Index Scan uq_sales_order_dataset_id_outlet_id_business_date_ticket_key | 100 | 0.341 | 1.133 | 1 / 8 | 11 / 0 |
| lines | Index Scan uq_order_line_dataset_id_order_id_line_key | 1 | 0.237 | 0.047 | 4 / 0 | 8 / 0 |
| customer | Index Scan ix_order_customer | 22 | 0.122 | 0.774 | 6 / 19 | 5 / 0 |
| menu | Index Only Scan ix_line_dish | 25 | 0.105 | 0.237 | 21 / 3 | 0 / 0 |
| events | Index Scan ix_event_service | 25 | 0.436 | 0.037 | 2 / 2 | 104 / 5 |
| batch | Seq Scan  | 1 | 0.997 | 0.021 | 1 / 0 | 58 / 3 |

The normal scoped runtime used six indexed plans and a sequential scan for the tiny batch table; no temporary blocks were used. Inventory history ran on 1,149,776 movement records. All seven measured execution times were below 1.2 ms; the seven single bounded queries are not evidence of universal analytics performance. No additional index is justified. Earlier Linux measurements remain separately recorded above.

## Acceptance checklist

| # | Requirement | Result and evidence |
|---|---|---|
| 1 | Source and database review | Met. Six pinned originals, 54 scenario files and physical mappings |
| 2 | Reusable pipeline | Met. Separate intake, staging, adapters, persistence, controls and CLI |
| 3 | Readers and adapters | Met for pinned releases and reviewed template preview |
| 4 | Manifest integrity | Met. Publisher pins, scenario identity and tamper tests |
| 5 | File validation | Met. Schema, encoding, size, inventory and workbook checks |
| 6 | Record validation | Met. Required values, dates, formats, precision and categories |
| 7 | Relationship checks | Met. Scoped keys, source replay and constrained writes |
| 8 | Business rules | Met. Source and database controls above |
| 9 | A1 limitations | Met. Partial linkage, occurrence retention and withheld classifications |
| 10 | Missing demand | Met. Five gaps distinct from 56 product zeros |
| 11 | Duplicate policy | Met. Repeated A1 occurrences, day conflicts and release replay |
| 12 | Quarantine | Met. Field codes, severity, coordinates and summaries |
| 13 | Metadata | Met. Batch history, actual source times, digests and dispositions |
| 14 | Isolation | Met. Concurrent scoped imports and cross-scope tests |
| 15 | RLS context | Met. Forced policies, role checks and pooled transaction cleanup |
| 16 | Transaction boundaries | Met. All-or-nothing promotion, independent attempt record |
| 17 | Recovery | Met. Injected failure, interrupted trial and retry |
| 18 | Idempotency | Met. All four replays kept revision 1 and original business counts |
| 19 | Small B | Met. 11,205 accepted |
| 20 | Full B | Met. 1,984,539 accepted |
| 21 | Public imports | Met under the documented limited evidence policy |
| 22 | Source and target differences | Met. Counts, shared origins and multiset checks |
| 23 | Financial controls | Met for the simulation only |
| 24 | Inventory controls | Met. Movement order, value, policy balance and lineage |
| 25 | Catering and waste | Met. Billing, charges, direct and prepared losses |
| 26 | Import performance | Met. Separate Linux and Windows timing/storage; Linux process memory only |
| 27 | Query performance | Met. Seven actual plans with buffers |
| 28 | CLI and verification scripts | Met. Windows full script exited 0; CLI and Python runner passed |
| 29 | New automated tests | Met. Included in 141 passing tests |
| 30 | Regressions | Met. Linux and Windows regressions, Compose and host Git checks passed |
| 31 | CI coverage | Met for workflow configuration. Remote result pending publication |
| 32 | Documentation | Met. I03–I08 remain partial across the wider project |
| 33 | Publication boundary | Met for the delivered patch. No user-side staging review yet |
| 34 | Phase boundary | Met. No business API, dashboards, models, segmentation, reporting or deployment |

## Change review and handoff

Read-only Git status and ordinary git diff --check could not run against the archive because it has no .git directory. No repository was initialized. A clean extraction of the exact base supplied the comparison. Offline git diff --no-index --check produced no whitespace diagnostics. The patch passed git apply --check --whitespace=error-all on that extraction. Applying it in a separate scratch copy reproduced the reviewed files byte for byte. The 38 paths below include 22 new files and 16 modifications. The patch contains code, tests, migrations, workflow, scripts and documentation only. Generated CSVs, public originals, private spools, role secrets, local reports, database files, environments, caches and frontend artifacts are excluded. No staging, commit or push occurred.

Finalization on the available implementation snapshot changed README, this report, phase status, traceability and testing documentation only. Ruff 0.14.10 with the exact CI command exited 0; the two targeted offline schema tests passed, comparing all 39 model tables, versioned migration SQL, forced policies and reverse order. The 38-path base comparison had no whitespace diagnostics. The finalization patch passed Git apply validation and reproduced the expected files byte for byte. The live Windows checkout is not accessible here; the publication script checks the live base, remote, exact change set and reviewed blob identities, reruns Ruff and schema checks, and requires user review before commit. No full-scale import was repeated.

Approved subject — **Add dataset ingestion and validation pipeline**. Finalization changes documentation only. The 38-file boundary remains unchanged. The final handoff verifies exact file contents in the live Windows checkout before manual staging. Publication and remote CI remain pending.

| Change | Project-relative path |
| --- | --- |
| modified | .github/workflows/ci.yml |
| modified | README.md |
| new | backend/alembic/versions/0002_observations.py |
| new | backend/alembic/versions/0002_observations.sql |
| new | backend/app/etl/__init__.py |
| new | backend/app/etl/cli.py |
| new | backend/app/etl/load.py |
| new | backend/app/etl/performance.py |
| new | backend/app/etl/pipeline.py |
| new | backend/app/etl/public.py |
| new | backend/app/etl/simulated.py |
| new | backend/app/etl/source.py |
| new | backend/app/etl/stage.py |
| new | backend/app/etl/storage.py |
| new | backend/app/etl/template.py |
| modified | backend/app/models/__init__.py |
| new | backend/app/models/observations.py |
| new | backend/requirements-etl.txt |
| modified | backend/tests/disposable.py |
| new | backend/tests/test_etl.py |
| new | backend/tests/test_etl_db.py |
| modified | backend/tests/test_schema.py |
| modified | backend/tests/test_storage.py |
| new | backend/tests/verify_imports.py |
| modified | docs/ARCHITECTURE.md |
| modified | docs/DATABASE_SCHEMA.md |
| modified | docs/DATASET_STRATEGY.md |
| modified | docs/DATA_DICTIONARY.md |
| modified | docs/DECISIONS.md |
| new | docs/ETL.md |
| modified | docs/KPI_DEFINITIONS.md |
| new | docs/PHASE_04_REPORT.md |
| modified | docs/PHASE_STATUS.md |
| modified | docs/SECURITY_AND_PRIVACY.md |
| modified | docs/TESTING.md |
| modified | docs/TRACEABILITY.md |
| new | scripts/etl.py |
| new | scripts/verify_etl.ps1 |

# Local ingestion and recovery

Use this guide for the four approved releases. For measured evidence see [the run report](PHASE_04_REPORT.md). All data is public or simulated. No company records are authorized.

## Verify without changing development data

Use Windows PowerShell 5.1 from the repository root. The [foundation prerequisites](../README.md#windows-setup) include the existing Python 3.12 virtual environment, Node 24 dependencies, Chrome, Docker Desktop, local .env and available ports 5433, 8001 and 3001. Keep enough free space for PostgreSQL data, temporary copies, indexes and write-ahead logging. The database size in a report excludes WAL and host spools.

Follow the [dataset guide](../data/README.md) only for missing inputs. Reuse existing profile folders. The default layout has data/generated/small and data/generated/full, with source.json under each of data/raw/A1 and data/raw/A2. A single nested generation run is detected. For multiple runs pass -Generated with the directory containing small and full. The raw parent can be supplied using -Raw.

~~~powershell
Set-Location D:\Projects\chinar-hospitality-intelligence
.\scripts\verify_etl.ps1 -Full
~~~

Omit -Full for small only. The script checks native exits, installs the pinned overlay into the project virtual environment, validates inventories, calls the [existing regression script](../scripts/verify_database.ps1), then runs [isolated imports](../backend/tests/verify_imports.py). Tests provision random databases using the local bootstrap login, migrate as their limited owner, import as their limited runtime and drop only their own test resources. Test imports do not populate chinar_dev. No reset or volume deletion. Results go under ignored data/profiles/etl-*. Keep the run directory and share only aggregate results. A failure stops the script.

## Operator CLI

From the root, use the following commands for non-mutating input inspection. Substitute the directory containing the selected manifest with --root if needed. Each command selects one release. No implicit discovery across scopes.

~~~powershell
$py = (Resolve-Path .\.venv\Scripts\python.exe).Path
& $py -m scripts.etl inspect B-small
& $py -m scripts.etl preview B-full --root data\generated\full
& $py -m scripts.etl validate A1
& $py -m scripts.etl validate A2
~~~

Inspect verifies file inventory, sizes and hashes. Preview and validate additionally build a complete temporary mapping, return aggregate controls, a sample of coordinates and target counts, then remove the spool. They do not connect to PostgreSQL. Exit 0 means success under the selected policy, 1 means validation or execution failure and 2 indicates command syntax. A1 warnings and quarantines are expected outcomes. Monitor stderr for progress and stdout for JSON.

### Optional persistent demonstration

Use this procedure only on the authorized, dedicated local chinar_dev database. Confirm the target and inspect pre-existing roles and schema first. Follow [owner provisioning and migration](TESTING.md#applying-the-schema-separately) once. Check Alembic head 0002_observations. Use the normal chinar_app role for ETL with TEMP on that database. On a hardened database the administrator can grant TEMPORARY on that database to chinar_app alone. The owner handles new registrations separately. Select one release from B-small, B-full, A1 or A2.

~~~powershell
$py = (Resolve-Path .\.venv\Scripts\python.exe).Path
$scope = 'B-small'
$owner = Get-Credential -UserName chinar_owner -Message 'Offline registry login'
try {
    $env:CHINAR_OWNER_PASSWORD = $owner.GetNetworkCredential().Password
    & $py -m scripts.etl register $scope
    if ($LASTEXITCODE -ne 0) { throw 'Registration failed' }
} finally {
    Remove-Item Env:CHINAR_OWNER_PASSWORD -ErrorAction SilentlyContinue
    Remove-Variable owner -ErrorAction SilentlyContinue
}
foreach ($action in @('import','history','issues','reconcile')) {
    & $py -m scripts.etl $action $scope
    if ($LASTEXITCODE -ne 0) { throw "Failed $action" }
}
~~~

Register validates fingerprints and creates a revision-zero registry record and operator grant. Registration alone never establishes data coverage. Consumers must require a committed receipt and matching positive revision. Running import explicitly confirms a fresh end-to-end validation. There is no reliance on earlier preview state. Import and reconcile support --chunk-bytes between 4,096 and 16,777,216, default 1 MiB. This controls COPY transport only. Reconcile stages again and compares against the current revision without modifying business or audit rows. History and issues use the checked-in catalogue even when originals are offline. History lists up to 100 recent attempts. Null row counts on an aborted or replayed batch indicate no new coordinates. Use the original committed receipt for coverage.

## Approved source contracts

[Physical mappings](DATA_DICTIONARY.md#physical-source-mapping) and [types](DATABASE_SCHEMA.md) define conversions for all 27 B files and six public files. [Source readers](../backend/app/etl/source.py) compare acquisition metadata with the trusted release catalogue and profiling evidence. Never point the catalogue at an unreviewed directory. A fingerprint identifies the canonical sorted JSON of the pinned manifest. Local acquisition or generation time and the Python 3.12 patch build may differ for byte-identical inputs. The first local source time is retained independently of the import clock. UTF-8 CSV, optional BOM for public files, semicolon delimiter for A2, exact fields, unique headers, positive sizes up to 80,000,000 bytes per file. Duplicate filenames, links in place of files, extra source spreadsheets, malformed metadata or altered content fail. Public SHA-256 pins are also checked against the acquisition module. Use trusted, access-controlled input folders throughout the run.

| Release | Contract and decisions |
|---|---|
| B-small and B-full | Independent scenario IDs, configuration digests and inventories. Never combine them. The original validator checks units, required values, keys, dates, daily coverage, discounts, refund limits, service, production, procurement, costing and ledger conservation. Any critical violation blocks the entire release. Source rejected.csv represents unavailable demand and remains a valid fact. |
| A1, bfkvybtpj6.2 | One evidence record per Receipt_ID with original local date, clocks, flags and nominal header components. No service status, timezone or reporting currency inferred. One qualifying item observation per file occurrence. Exact menu code, positive Count, nonnegative Price and exact extension required. Negative or inconsistent lines and unresolved codes go to quarantine. Category, food classification, units and recipe yields remain unproven. All menu, ingredient and recipe rows retain coordinates and reasons only. |
| A2, xv5kp6mxv7.1 | One verified source date supplies seven product counts, including zeros. Weekdays and three totals are validation controls. Original date order is immaterial. Duplicate identical daily counts produce a duplicate outcome, conflicting counts block ingestion. Keep unknown dates absent. Neither the index nor the supplied predictors enter the target. |

**Interchange preview.** A future operator can run `python -m scripts.etl template data\incoming\demand.xlsx` or the same command with a UTF-8 comma-separated CSV. The exact header is `date,CALAMARI,FISCH,GARNELEN,HAEHNCHEN,KOEFTE,LAMM,STEAK`. Use ISO date text and whole nonnegative counts. Columns may be reordered. XLSX requires one visible Demand sheet with consecutive rows and cells A–H, an ordinary worksheet relationship and values or strings only. Files are limited to 2 MB, expanded XML to 8 MB, 10,000 observations and a cooperative 15-second parsing deadline. Unsupported archive parts, macros, external targets, formulas, hidden rows, unsafe XML and extra sheets fail. The [reader](../backend/app/etl/template.py) returns normalized counts by date and a separate summary. The CLI emits only counts and up to 20 error coordinates. Resolve errors and preview a new copy. This reader cannot replace publisher bytes or register arbitrary inputs. A new business source needs a reviewed identity, mapping, permissions and coverage policy before promotion.

## Atomicity, issues and recovery

1. An operator grant, restricted role, active row policies and matching catalogue identity are mandatory. The [orchestrator](../backend/app/etl/pipeline.py) serializes each dataset with a transaction-scoped advisory lock. A short second transaction commits the previewing attempt and expected fingerprints. Source identification failures before opening the attempt return an error only. Never use the bootstrap or owner login for ordinary imports.
2. Lock the dataset row and check the base revision. An exact replay rechecks source bytes, records a replay audit and returns the original receipt. An incompatible manifest, mapping or prior revision fails. No forced replacement. Corrections need a separately reviewed release and distinct ID. Business keys and source coordinates remain unique in scope. File renames or reordering release bytes invalidate the pinned inventory.
3. Validated records go to private temporary files with explicit field names. The [loader](../backend/app/etl/load.py) uses COPY into one transaction-local temporary table at a time, then constrained INSERT SELECT under RLS in dependency order. The database checks all keys and signs. No ORM objects per fact or per-row SQL. B indexes only required parent lookups. A1 retains bounded identifier, amount and digest indexes for its fixed release. No unbounded arbitrary-size input.
4. All validated outcomes, including A1 quarantines, belong to one atomic release. A fatal error never publishes a subset. A source row ID encodes the sorted file position times 10 million plus its 1-based CSV record number including the header. File IDs include the attempt number. The digest covers the parsed, minimized row. Staff columns are excluded before hashing. Look up issue by dataset, source file, source row and batch. The attempt clock dates those issues. Repeated values alone do not establish identity.
5. Within the publication transaction the batch passes through ready and committing. Exact multiset comparison of every mapped column plus table counts detects missing, extra or altered facts. Separate SQL checks compare financial totals, event charges, waste, movement values and closing quantities. A failed check rolls back the new facts, revision, success receipt and audit together. The durable batch becomes invalid or failed in another transaction. If the process dies, the next locked attempt closes abandoned work before checking for an existing commit. A lock timeout is retryable after the other writer finishes.
6. A successful first import advances revision 0 to 1. Later readers must bind derived results to dataset ID, manifest hash, revision and mapping version. Replays leave these unchanged. Future changes invalidate incompatible results. Forecast creation, HTTP preview tokens and end-user authentication are outside the local CLI.

| Diagnostic | Response |
|---|---|
| Missing file, size or checksum | Restore the approved original to a fresh directory. Verify offline. Never edit a public release or replace a trusted digest to make a file pass. |
| possible_repeat, no_items, subtotal_difference, clock_order | Preserve each occurrence. Do not infer missing items, service duration or financial coverage. |
| unresolved_menu, unresolved_receipt, ambiguous_amount | Inspect the exact source coordinate privately. Withhold that item. Do not invent a product, receipt, credit or unit price. |
| unverified_classification, unknown_yield, unresolved_recipe, invalid_recipe_input | Keep reference evidence outside operational stock and costing. New semantics require review. |
| Failed or interrupted | Check history and logs for the failed stage. Resolve permission, capacity or input faults. Verify the same release and rerun import. A committed receipt wins even if the client lost its response. Review leftover private temp files from a killed process before removing only that run's files. |

## HTTP preview and confirmation

Register the selected release offline first. The API accepts B-small or A2 only for promotion. Send POST to /api/v1/datasets/{dataset_id}/imports/preview?mapping=hospitality/1 with repeated multipart files fields containing all pinned CSV files under their exact basenames. The scope selects the trusted server manifest. Each upload must match its SHA-256 inventory and the installed release must validate independently. The preview reports full validation, headers, counts, issues and at most three coordinate samples. Uploads do not replace installed files.

Use a simple unquoted alphanumeric, dash or underscore boundary, ordinary Content-Disposition and optional Content-Type. Maximum 32 parts, 2,000,000 bytes per file and 2,100,000 bytes total. Demand templates use mapping=demand on A2 with one CSV or XLSX. The existing parser validates a temporary generated path that is removed on exit. This format is preview-only. Invalid completed previews have no commit token. Structural transport failures return a safe 4xx response.

Within 15 minutes POST to the same imports root followed by /{attempt}/commit. Set Idempotency-Key to the returned idempotency_key. Send JSON containing token, digest, expected_revision from context.revision and expires as integer Unix seconds from expires_at. Use Content-Length and at most 4096 bytes. Confirmation is bound to the mapping, release, digest, revision, attempt and expiry. Restart invalidates preview tokens. Revalidate before retrying. The installed source is checked again before ETL. A replay returns the original batch and zero inserts with a separate attempt_batch. The durable batch starts at execution. A preview alone creates no business or history rows.

A1 and B-full use the operator CLI above. Run one large job at a time. No background HTTP worker or durable queue is offered. Poll imports and batch details for progress. During promotion the durable status can remain previewing until the transaction ends. Follow the existing interruption and replay procedure. Batch outcomes count source records. Issue occurrences may overlap. Replayed and failed attempts may have no row counts. Business rejections are separate from ETL issues.

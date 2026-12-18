# Phase 02 completion report

18 December 2026 · Chinar Intelligence · Windows · base b6331f4c9842ee2ab2a1615a7f483830553acd6a

**PASS. All 21 acceptance criteria met.** Six publisher originals passed checksum verification and were inspected. Both simulated releases reconciled. The full replay reproduced all 27 CSVs. The Windows host rerun cleared the live regression check. The user has explicitly approved Git finalization. No Phase 03 work or database import occurred.

## Source selection and access

The two selected releases answer different questions. A1 reveals how a receipt, its rows and menu codes relate. A2 supplies substantially longer daily product histories. Preserve these separate units of observation. Never combine either with simulation. None represents Chinar.

| Source and version | Evidence and access | Decision |
|---|---|---|
| [Sandwich Analytics Part II: Transaction and Weather Data for 10 Quickserve Sandwich Locations Over a One Year Period](https://data.mendeley.com/datasets/bfkvybtpj6/2), Mendeley Data v2, 23 Dec 2020, DOI 10.17632/bfkvybtpj6.2 | Trent Spaulding, Hayden X. Laws, Veronika W. Davenport, Edgar E. Hassler and Joseph A. Cazier. CC BY 4.0. Eleven listed CSVs. Five inspected. Staff fields require restricted handling. | Select for detailed POS structure, linkage and coverage investigation. A single chain, incomplete rows and unverified money semantics constrain business use. |
| [Restaurant Sales Data with Features](https://data.mendeley.com/datasets/xv5kp6mxv7/1), Mendeley Data v1, 6 Nov 2019, DOI 10.17632/xv5kp6mxv7.1 | Fabian Taigel. CC BY 4.0. One CSV. No direct identity columns observed. | Select for daily servings at one Stuttgart restaurant. Missing days and derived attributes limit forecasting. No financial ledger. |
| [Anonymous Transactional Dataset](https://data.mendeley.com/datasets/kcgf45y24m/2), Mendeley Data v2, 21 Jan 2026, DOI 10.17632/kcgf45y24m.2 | Mychael Maoeretz Engel, Ford Lumban Gaol, Aditya Kurniawan and Widodo Budiharto. CC BY 4.0. Products.csv 14.6 KB and Transactions.csv 5.16 MB displayed with individual download links. No transfer attempted. | Exclude. Publisher describes cleaned Indonesian POS data for Jan–Sep 2025 with customer and refund fields dropped. Useful for product associations, shorter history and less documented cost detail. Anonymous by description, privacy unverified. |
| [Recruit Restaurant Visitor Forecasting](https://www.kaggle.com/competitions/recruit-restaurant-visitor-forecasting/data), Kaggle, Recruit Holdings | Kaggle credits Addison Howard, Haruka Yui, Mark McDonald and Will Cukierski. Competition began 29 Nov 2017. No distinct file publication date, version or DOI verified. Eight zipped CSVs, 27.3 MB displayed. | Exclude. Visitor counts, reservations and location data measure traffic. Outlet linkage risk, individual identities unverified. Sign in or register and personally accept the [competition rules](https://www.kaggle.com/competitions/recruit-restaurant-visitor-forecasting/rules) before access. Restrict to permitted use and prevent redistribution to nonparticipants. No rules accepted or files obtained. |

Kaggle lists air_reserve, air_store_info, air_visit_data, date_info, hpg_reserve, hpg_store_info, sample_submission and store_id_relation, each ending in .csv.zip. The viewer showed 619.91 kB for air_reserve. Other individual byte sizes were not verified.

All three Mendeley listings show [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Retain authors, title, version, DOI, notices, licence link and indication of changes. No endorsement or waiver of personal rights implied. This work adds aggregate diagnostics to unchanged originals. Git candidates contain no source rows. Neither financial currency nor private identities were inferred.

## Measured originals

The shell failed DNS resolution for Mendeley. Signed-out browser transfers succeeded. Both large-file event waits timed out, but both individual CSVs eventually arrived intact. A 19.6 MB publisher ZIP was also retrieved to confirm the receipt member. Its unselected members were not extracted. Downloads remain local outside the repository, including the original ZIP containing Payment.csv. Protect those copies as well as the ignored originals. The script verified SHA-256 against publisher file views before accepting any release. [A1 manifest](../data/manifests/A1.json) and [A2 manifest](../data/manifests/A2.json) include the individual URLs, bytes, timestamps, hashes, version and attribution. Direct Python network transfer remains unverified. The local-file acquisition mode was exercised.

| Release and file | Bytes | Rows | Fields | Exact repeats beyond first |
|---|---:|---:|---:|---:|
| A1 Receipt.csv | 71,402,680 | 575,507 | 17 | 0 |
| A1 Item_on_receipt.csv | 59,225,253 | 1,048,575 | 7 | 169,946 |
| A1 Menu_item.csv | 30,308 | 560 | 7 | 0 |
| A1 Ingredient.csv | 6,375 | 279 | 2 | 0 |
| A1 Ing_in_item.csv | 1,676 | 78 | 5 | 0 |
| A2 data_preprocessed.csv | 962,803 | 760 | 293 | 0 |

Other A1 entries, in archive bytes, were Payment.csv 23,593,259, hourly_weather.csv 2,910,922, SA1_AppWichStoreAttributes.csv 1,427, SA1_county_crime.csv 667, SA1_county_demographic.csv 830 and SA1_county_employment.csv 355. Tender identifiers, geographical context and observed weather were unnecessary for the selected checks.

The [dictionary](DATA_DICTIONARY.md) maps keys and columns. [A1 profile](../data/evidence/A1.profile.json) and [A2 profile](../data/evidence/A2.profile.json) preserve the full ordered schemas, types, empty counts, distinct counts, categorical distributions, signs, numeric summaries, date checks and cross-file results. Field names are evidence, and mapping interpretations remain conditional.

### A1 findings

- Receipt dates cover 357 distinct days from 1 April 2012 through 24 March 2013 across ten stores. No invalid date or clock formats. Eleven end times precede start times. Midnight crossing is possible but unresolved. The exact receipt ID is unique. Store, date and check number repeat 1,209 times. Staff name fields are populated and suppressed in profiles.
- All item IDs link to headers, covering 390,273 distinct receipts. Another 185,234 headers have no item row. The item file has exactly 1,048,576 rows including header, consistent with a possible spreadsheet limit. Truncation is unproven. Receipt plus menu code repeats 169,957 times. Retain every occurrence.
- 497,836 item rows fail the exact menu join. No matched code resolves to the 62 menu coupon codes. Count ranges from 1 to 256, with 37,417 upper-fence observations. There are 4,658 negative and 315 zero prices. Food_Cost has 22 negatives. Eight price-times-count discrepancies and zero cost-times-count discrepancies occurred. A source cost field does not establish historical food-only COGS.
- All headers reconcile Sub_Total less Discount_Amt plus Tax to Total. Return equals 1 on 2,357 headers. Of matched receipt IDs, 190,075 show different summed Sales_Total and header Sub_Total. The cause is unknown. No tender, refund or bundle reconstruction was attempted.
- Only 47 menu codes have ingredient links. Eighteen link rows lack matching menu codes, none lacks an ingredient, one has blank Unit and one has zero Quantity. No recipe yield or validated unit conversion. No corrections applied.

### A2 findings

Month.day.year parsing agrees with all weekday flags. The 760 unique observations span 4 October 2013 through 7 November 2015. Missing dates are 25 Dec 2013 and 24, 25, 26 and 31 Dec 2014. No blank fields. No negative product counts. Product zeros occur on 32, 21, 1, 1, 0, 1 and 0 dates respectively in dictionary order. Daily totals range from 12 to 333 servings with 32 potential outliers. All seven products and both subtotals reconcile on every observed day. Scientific notation in six precipitation features initially failed simple decimal recognition. After parser correction and reinspection no numeric parse failures remained.

| Source | Supported evidence | Withhold |
|---|---|---|
| A1 | I01. Descriptive receipt activity by store, date and clock for B06 investigation. Partial product evidence for B02. Header arithmetic for G01 investigation. | No certified K01–K11, K27, K29 or K30. Unknown currency, fulfilment, discounts and returns, incomplete items and unverified cost basis. No operational C–F, stock, catering, customer or reliable forecast history. |
| A2 | I01 and K29 observed servings for H01/H02 and later H05/H06 on eligible contiguous dates. | No B05, C–G, H03 or H04. No tickets, identities, prices, credit ledger, costs, recipes, stock, events or expenses. Supplied derived features may leak outcomes. |
| B | I02 and scoped inputs for B–H with explicit coverage, stockouts and actual issues. | No empirical Chinar claims, model scores, business module completion or public-data validation by simulation. |

## Simulated hospitality operations — not Chinar records

Python 3.12.10, generator 1.0, schema 1, revision 1, seed 20261218, Asia/Kolkata. The [guide](../data/README.md) supplies exact Windows commands and assumptions. The [field map](DATA_DICTIONARY.md) describes the 27 linked CSVs. [Small](../data/manifests/B-small.json) and [full](../data/manifests/B-full.json) inventories include generator and dependency hashes. Generator code SHA-256 is 4db71618bfc780c7a7a6364e0b359ae63be51bb6fa3978ce508d7484e294bbea.

| Release | Inclusive dates | Rows | CSV bytes | Generation incl. hashing |
|---|---|---:|---:|---:|
| B-a8c70231b2443961 small | 1–28 Jan 2024 | 11,205 | 619,719 | 0.429 s |
| B-503be444d015d7d5 full | 1 Jan 2024–31 Dec 2025 | 1,984,539 | 123,697,093 | 14.199 s |
| Full repeat | Same | 1,984,539 | 123,697,093 | 12.801 s |

All 27 full hashes matched after re-reading both directories. The SHA-256 of the sorted file-inventory JSON using Python json.dumps with sort_keys=True and default separators is b0586afb5cc8b731f619e1aedef5abc4ebae29355fd40065a97eeb0d56c79636. The repeat test also compares all small inventories and verifies different order amounts with seed 12. Timestamps are outside canonical CSVs. Measurements apply to this machine only.

| Entity | Small | Full | Entity | Small | Full |
|---|---:|---:|---|---:|---:|
| outlet | 1 | 3 | customer | 80 | 3,000 |
| category | 8 | 8 | dish | 64 | 64 |
| unit | 2 | 2 | ingredient | 104 | 104 |
| recipe | 64 | 64 | part | 384 | 384 |
| supplier | 4 | 18 | policy | 104 | 312 |
| event | 5 | 371 | event_menu | 20 | 1,484 |
| reservation | 120 | 8,904 | coverage | 28 | 2,193 |
| orders | 290 | 66,268 | line | 659 | 153,608 |
| refund | 12 | 2,755 | expense | 89 | 6,899 |
| purchase | 910 | 128,815 | lot | 1,014 | 129,127 |
| movement | 5,543 | 1,149,776 | closing | 104 | 312 |
| batch | 659 | 153,608 | serving | 659 | 153,608 |
| waste | 243 | 21,584 | adjustment | 6 | 609 |
| rejected | 29 | 659 | | | |

### Reconciliation

[Small replay](../data/evidence/B-small.validation.json) and [full replay](../data/evidence/B-full.validation.json) each returned exit 0, zero critical errors and one warning about rejected demand. Each checked sequential primary keys, scoped references, types, chronology, financial rules, reservations, issue quantities, lot balances and exact costs. These results cover this scenario contract only.

- Full gross INR 35,407,660.00 less INR 1,395,805.75 discounts and INR 335,950.69 posted credits gives INR 33,675,903.56. Tax INR 1,700,650.52 stays outside revenue. All 64,509 completed tickets reconcile. The other 1,759 have no fulfilled lines. Small net is INR 210,965.88. Credits never restore stock.
- For each policy, signed lot movements equal terminal units. No negative balances. Full value in milli-paise is 5,058,147,600 opening + 1,220,455,346,116 receipts − 1,138,744,750,223 issues − 82,671,276,709 raw losses − 163,862,686 shrinkage = 3,933,604,098 closing. No physical quantities were added across units.
- All 332 delivered events have one bill, four menu lines tied to attendance, matching production and direct transport. All 39 cancellations released reservations with no bill. Quotes never enter sales. Five small events were delivered.
- 16,257 raw losses each match one negative movement. 5,327 surplus portions have only batch references. Full served cost INR 11,158,790.27 and prepared loss INR 228,657.23 are rounded for display. The exact fractions sum to all issue value. The first trial truncated fractional milli-paise in waste detail. The final files preserve numerator and denominator. Dry and perishable shelf lives were also differentiated before regenerating.
- Full coverage includes 2,187 open and six closed outlet-days. All 659 unfilled dish requests reflect stockouts. 18,471 orders have no identified customer. Use fulfilled demand with censoring warnings. See the [forecast protocol](ML_STRATEGY.md) for information cutoffs. No model fitted.

## Verification record

Commands ran on Windows with Python 3.12.10, pip 25.0.1, pytest 8.4.2, Ruff 0.14.10, Node 24.18.0 and npm 11.16.0. The repository venv was first on PATH. No new dependency. [Reproduction commands](../data/README.md) and the [foundation procedure](TESTING.md) give the complete invocation sequence.

| Check | Observed outcome |
|---|---|
| Source and Git review | Clean main at entry. Inspected git show -1 and the workflow. [Foundation run 4](https://github.com/SwayamMandhani06/chinar-hospitality-intelligence/actions/runs/50283184313) succeeded for b6331f4. The earlier Foundation run failed. Separate Copilot branch runs required action and were left alone. git ls-remote origin refs/heads/main failed DNS twice. Current remote synchronization remains unverified. |
| Public CLI from repository root | python -m scripts.hospitality.acquire with each scope and --from-dir pointing at Downloads exited 0 for both. python -m scripts.hospitality.profile with each scope and --out data/profiles/review exited 0 after parser changes. Reviewed aggregate outputs copied into evidence and manifests. |
| Simulation from root | python -m scripts.hospitality.simulate small and full exited 0. Repeated full with --out tmp/full-recheck exited 0. python -m scripts.hospitality.validate for each default directory with --report data/profiles/small.checked.json or full.checked.json exited 0. Independent Python comparisons confirmed identical hashes. |
| Backend directory | python -m pip install -r requirements.txt, python -m pip check, python -m alembic heads and exact CI command python -m ruff check . ../scripts exited 0. No migrations. Root python -m ruff check backend scripts also passed. Initial lint findings in new files were fixed without disabling checks. |
| Dataset tests | Initial 38 passed, one failed because a recipe shortfall produced a generic issue-order error. Added a distinct shortfall diagnostic, corrected the assertion and added join and scientific notation fixtures. Final python -m pytest -q tests/test_datasets.py exited 0 with 41 passed. Includes altered data with recomputed hashes and a CLI failure exit test. |
| Backend and development scripts | Both python -m pytest -q --tb=short and the final exact CI command python -m pytest -q exited 1 with 61 passed and one failed, no skips. test_postgres_application_connection expected HTTP 200 and received 503. python -m pytest -q -m "not integration" exited 0 with 61 passed, one deselected. Integration retry exited 1 with one failure and 61 deselected. One existing Starlette TestClient deprecation warning per combined run. |
| Live stack | docker compose config --quiet exited 0. Scoped Compose ps and start --wait postgres both exited 1 with Docker engine pipe access denied. python scripts/check_stack.py --launch --verify-only returned 1 after frontend and health 200, readiness 503. No outage induced. Existing server context managers with check(True) and PLAYWRIGHT_CHANNEL=chrome passed one real unavailable-state browser test in 7.0 s, exit 0. Healthy and recovery paths remain unverified for this revision. |
| Frontend | npm run lint, npm run typecheck, npm test and npm run build all exited 0 in frontend. Six tests passed. A separate copy of tracked frontend files under tmp/phase02-web initially failed npm ci with ENOTCACHED and a cleanup warning. With npm_config_offline=true and npm_config_cache set to project tmp/npm, npm ci installed 451 packages and exited 0. All four checks passed there too, including six tests and the three-page build. Existing ESLint and whatwg-encoding deprecations, esbuild install-script notice. No online dependency audit or Linux run claimed. |
| Repository checks | git diff --check and git diff --cached --check returned 0. Empty index diff. Python checked 19 untracked files separately with git diff --no-index --check against NUL, local links, table widths, 63 matrix IDs and 60 manifest entries. git check-ignore confirmed raw, working profiles, generated files and scratch are ignored. |
| Sensitive data | Scanned 71 candidate paths for local credential values, common key/token patterns, userinfo URLs, email and receipt identifiers. Matches were the existing negative URL fixture and one invented ticket ID in tests. Reviewed category labels and confirmed staff values suppressed. No real secret or private row found. Limited static scan, no independent audit. |

## Scope and change inventory

- Modified .gitignore and backend/pyproject.toml for local data exclusion and root imports during pytest. Added backend/tests/test_datasets.py. No application code, frontend, lockfile or CI workflow changed.
- Added scripts/hospitality modules for package initialization, files, acquire, profile, menu, schema, simulate and validate. Added data/README.md, four inventories in data/manifests and four aggregate reports in data/evidence. Ignored work products are outside the candidate set.
- Updated README.md and nine documents in docs covering DATASET_STRATEGY, DATA_DICTIONARY, DATABASE_SCHEMA, KPI_DEFINITIONS, ML_STRATEGY, TESTING, DECISIONS, TRACEABILITY and PHASE_STATUS. Added this report. I01 and I02 verified. N01, N02 and N05–N09 remain partial. Downstream business functions remain planned.
- [Logical refinements](DATABASE_SCHEMA.md) preserve source positions, separate daily observations, support rejection records and keep closing balances as controls. No material architecture or KPI change. The [decision register](DECISIONS.md) records the choices.
- The approved publication comprises 12 modified paths and 19 new paths. The commit subject is "Add hospitality datasets and reconciliation checks". Confirm the live branch, review the exact staged diff and compare the pushed hash with the live remote before closing publication.

## Acceptance checklist

| # | Criterion | Result |
|---|---|---|
| 1 | Four candidates evaluated | Met. Primary pages and file grids reviewed. |
| 2 | Selected originals acquired and inspected | Met. Six pinned CSVs across two independent releases. |
| 3 | Licences and restrictions | Met. Attribution, privacy and competition controls recorded. |
| 4 | Provenance and checksums | Met. Four manifests and repeat checks. |
| 5 | Actual schemas and quality | Met. Field maps, profiles and unresolved semantics retained. |
| 6 | Separation | Met for offline tools. No cross-source joins. |
| 7 | Configurable simulator | Met. Seed, calendar, scale and destination. |
| 8 | Small and full generation | Met. Timings and sizes above. |
| 9 | Relational integrity | Met. Both scopes checked independently. |
| 10 | Financial consistency | Met. Tax, credits and header checks. |
| 11 | Stock reconciliation | Met. Lot replay and 312 full closing controls. |
| 12 | Event revenue counted once | Met. 332 delivered, 39 cancelled. |
| 13 | Waste accounting | Met. Separate raw incidents and batch surplus. |
| 14 | Chronological readiness | Met at data-design level. Availability and gaps documented. No model claim. |
| 15 | Critical generated-data rules | Met. Zero critical errors on both outputs. |
| 16 | Corrupt inputs rejected | Met. Negative fixtures and CLI exit checked. |
| 17 | Tests and regressions | Met. Windows host verified all 62 backend tests and healthy Chrome connectivity after the restricted-shell failure. |
| 18 | Reproducibility | Met. 27 of 27 full CSVs identical and small repeat tested. |
| 19 | Documentation and traceability | Met. Matrix, decisions, source map and status updated. |
| 20 | Restricted material excluded | Met. Empty staging area and candidate scan reviewed. |
| 21 | Phase boundary | Met. No migration, import, API, dashboard, training, deployment or Phase 03. |

## Windows host verification on 18 December 2026

Use normal Windows PowerShell with Docker Desktop running at the repository root. The following verifies the existing project without deleting volumes or touching unrelated containers. Stop if a command fails. Use the documented foundation recovery rehearsal only when the project database can be interrupted safely.

~~~powershell
Set-Location D:\Projects\chinar-hospitality-intelligence
docker compose -p chinar-intelligence -f compose.yaml up -d --wait postgres
$py = '.\.venv\Scripts\python.exe'
& $py -m pytest backend -q
$env:PLAYWRIGHT_CHANNEL = 'chrome'
& $py scripts\check_stack.py --launch --verify-only
~~~

The user supplied the Windows PowerShell 5.1 transcript for the commands above. Compose reported chinar-intelligence-postgres-1 healthy in 0.5 s. All 62 tests passed in 7.06 s with one existing Starlette HTTPX deprecation warning and no skips. The frontend, health and readiness probes all returned HTTP 200. Chrome passed one connectivity test in 4.5 s, including retry. Numeric shell exit codes were not printed. This verify-only run left the database online and did not repeat the Phase 01 outage and recovery cycle.

## Approved final publication review

On 18 December 2026 the user explicitly approved Phase 02 technical verification and Git finalization. The exact GitHub Actions Ruff command passed again from backend, and the focused dataset suite passed 41 tests in 19.50 s. Both commands exited 0. All 60 local manifest file hashes matched. The two versioned publisher pages confirmed the recorded attribution and CC BY 4.0 licences. The final candidate review covered 71 paths, of which 31 are changed or new. No full generation was repeated. The earlier restricted-shell failure and the subsequent successful Windows verification above are retained as distinct results.

The browser confirmed main still points to b6331f4c9842ee2ab2a1615a7f483830553acd6a and Foundation run 4 succeeded for that revision. The Git CLI live remote lookup failed DNS. Staging the exact 31 intended paths failed with exit 128 (permission denied creating .git/index.lock). No commit or push was performed and no Phase 02 CI run was observed. Use normal Windows PowerShell to stage the reviewed paths, review the staged diff, commit with the authorized subject, push, compare the live remote hash and inspect the new workflow. Publication remains pending.

**Final technical verdict PASS.** Criterion 17 is resolved. All 21 criteria are satisfied. Git finalization is authorized but blocked in this environment. Phase 03 still requires separate explicit approval.

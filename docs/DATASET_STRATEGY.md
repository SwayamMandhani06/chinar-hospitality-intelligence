# Evidence, source isolation and simulation plan

The [Phase 02 evidence](PHASE_02_REPORT.md) supersedes the early candidate review below. Six pinned originals were acquired and inspected on 18 December 2026. Keep A1 for transaction quality and linkage analysis and A2 for independent observed-date demand experiments. Block full A1 revenue, menu and COGS mappings. Use the [scenario guide](../data/README.md) for the actual simulation parameters and the [field map](DATA_DICTIONARY.md) for accepted and rejected mappings. The releases have never been combined or imported.

## Database compatibility

[Physical mappings](DATA_DICTIONARY.md#physical-source-mapping) retain the exact release keys. A1 denomination, offset, status, cost and coverage remain unverified. Preserve one source coordinate per occurrence, omit staff and tender information, quarantine invalid or unresolved links and block promotion when required evidence fails. A2 has seven product counts per observed date, including true zeros. Leave the five missing dates absent and exclude outcome-derived and weather features. The two B scenarios have separate keys even with the same generator version and seed. No files were changed or loaded in Phase 03.

## Historical planning review

Reviewed 18 December 2026. This is a metadata and hosted preview review. No local acquisition, full-file profiling or import has been performed. Source statements, observed previews and future verification are distinguished below. All candidates are independent of Chinar.

## A · Public restaurant observations

### A1 · Primary transactional candidate

[Sandwich Analytics Part II, version 2](https://data.mendeley.com/datasets/bfkvybtpj6/2), DOI [10.17632/bfkvybtpj6.2](https://doi.org/10.17632/bfkvybtpj6.2). Trent Spaulding, Hayden X. Laws, Veronika W. Davenport, Edgar E. Hassler and Joseph A. Cazier, Mendeley Data, 23 December 2020. The repository identifies Appalachian State University. The authors describe 10 quick-service outlets over April 2012 through March 2013, over 575,000 item observations associated with receipts, recipe information and hourly NOAA weather. This is useful documented operational evidence. It is one chain and one year, so a complete year-over-year comparison or transfer to Chinar is unsupported.

The public file grid showed 11 CSVs. File sizes below are displayed sizes. Header observations come from the hosted version 2 preview. Do not borrow schemas from Part I, version 1 or any similarly named publication.

| File | Preview evidence | Decision |
|---|---|---|
| Menu_item.csv (29.6 KB) | Inv_Num, Item_Description, Size, Cat_ID, Cat_Description, Sub_Cat_ID, Sub_Cat_Description | Coupon entries appear among menu codes. Separate discounts, bundles and real dishes. A price in a description is insufficient evidence of sales value or currency. |
| Ingredient.csv (6.23 KB) | Ingredient_ID, Description | Examples include packaging. Classify food explicitly. Neither header establishes cost. |
| Ing_in_item.csv (1.64 KB) | Ingredient_ID, Inv_Num, Quantity, Unit, Unit_Amt | Candidate recipe links. Verify direction, yield, coverage and Unit_Amt semantics. Do not assume complete recipes or costs. |
| hourly_weather.csv (2.78 MB) | Weather_Station, Date, Hour, Air_Temp, Dew_Point, Pressure, Wind_Dir, Wind_Spd, Sky_Cond, Precip_1hr, Precip_6hr | Verify station mapping, units, sentinels and timestamp basis. Observed future weather is excluded from predictions. |
| Item_on_receipt.csv (56.5 MB), Receipt.csv (68.1 MB), Payment.csv (22.5 MB) | File listings confirmed. The item preview returned no usable rows in the inspection window. Headers and grain unverified for all three. | Determine header versus line versus tender empirically. Do not treat the repository's item count as orders. Avoid payment data unless essential and safe. |
| SA1_AppWichStoreAttributes.csv, SA1_county_crime.csv, SA1_county_demographic.csv, SA1_county_employment.csv | Listed, headers unverified | Only consider necessary outlet attributes after verifying joins. County context is outside the core scope. |

**Conditionally supported** after inspection are product demand, ticket counts, menu mix, categories and time trends. Revenue, AOV, discounts, credits, cancellations, hourly peaks and food costs each need independent evidence. The description discusses cost attribution, but a usable dated cost basis has not been verified. Stable customer IDs, event details, expenses, supplier receipts, stock, waste, tax treatment and currency are unconfirmed. Keep those features disabled on A1 until proven. Never assume a customer from a receipt, a particular currency from a dollar sign, or a catering booking from a party item.

### A2 · Independent demand benchmark

[Restaurant Sales Data with Features, version 1](https://data.mendeley.com/datasets/xv5kp6mxv7/1), DOI [10.17632/xv5kp6mxv7.1](https://doi.org/10.17632/xv5kp6mxv7.1). Fabian Taigel, Mendeley Data, 6 November 2019. The listing names the University of Würzburg and describes one Stuttgart restaurant with more than two years of daily servings. Publisher attribution and a versioned DOI aid reproducibility. This preprocessed single-site series cannot validate multi-outlet economics.

The grid showed data_preprocessed.csv (940 KB). The preview displayed 760 distinct nonblank DEMAND_DATE strings from 10.4.2013 through 11.7.2015 in display order. The sequence includes 10.13.2013, supporting month.day.year, hence 4 October 2013 through 7 November 2015. Recheck parsing, continuity and count against the full bytes. The viewer lists SHA-256 `eb7d66f029043e000016015666410ab0b6921d268b20c290a01b1c8949673e8b`. This has not been recomputed locally.

- Observed serving columns are CALAMARI, FISCH, GARNELEN, HAEHNCHEN, KOEFTE, LAMM and STEAK. Reshape one daily row to product-day facts. TOTAL, TOTAL_FISCHPROD and TOTAL_FLEISCH are reconciliation candidates, never additional products.
- Weekday, month and year flags, ISHOLIDAY, WEEKEND, lagged and cumulative demand, weekday means, ISOUTLIER_HIGH, ISOUTLIER_LOW and weather fields are present. Rebuild safe lags and calendar features from the date and past counts. Exclude same-day totals, outcome-derived flags and observed future conditions.
- Suitable for separate daily and complete-week demand evaluation. No ticket, customer, price, recipe, expense, inventory or event fields were identified in the header. No revenue, AOV, customer, profit or stock inference. Servings have no currency.

### Access, attribution and inspection gate

Both pages offered Download All and individual file links. Listings and selected previews were visible without sign-in. Download success, login requirements for actual transfers, encodings and byte integrity remain untested. Direct local network resolution failed during this review. Use the repository pages in an approved network environment. Both releases list [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Retain creator names, exact title, year, version, repository, DOI, licence link, supplied notices and a change log with every redistribution and report. Link attribution in the application. Do not imply endorsement.

In Phase 02, after approval:

1. Open each linked version, check DOI and licence again, expand Files, open file information and record original names, sizes and published SHA-256. Use individual Download file controls or Download All, following any legitimate access prompts. If restricted, record the exact error and request authorized copies or author clarification. Never substitute a mirror silently.
2. Save immutable originals in separate ignored release directories. Inspect archives safely before extraction. Compare each CSV using `Get-FileHash -Algorithm SHA256 -LiteralPath <file>`. Record retrieval time, URL, checksum, release and access conditions. Quarantine mismatches.
3. Read as text without evaluating formulas. Inventory encoding, delimiter, decimal and date conventions, missing markers, duplicate headers, precision, min/max dates, gaps and row counts. Profile identifiers as strings. Record null and invalid rates, unique counts, sample redacted rows and cross-table orphan counts.
4. For A1 test outlet/date/terminal/ticket and line uniqueness, join cardinalities, coupon signs, bundle breakdown, tax and tender reconciliation, negative rows, cost periods and recipe units. For A2 validate dates against weekday flags and compare seven products to any published totals. Do not infer a missing day is closed.
5. Publish an internal mapping, capability table and rejection log for each release. A blocked A1 remains a disclosed public-data gap. A2 may independently demonstrate forecasting. B cannot stand in as proof of a public import.

## B · Deterministic simulated hospitality operations

Use the permanent banner **Simulated hospitality operations · not Chinar records** on every B view and export, including a forecast's source. Choose INR explicitly for this scenario only. Use separate release IDs for every changed seed, configuration or generator version. Provide a small deterministic regression scenario and a longer multi-season demonstration configuration. Keep all parameters documented as assumptions.

1. Generate stable IDs in sorted order from a root seed and named random streams. Freeze calendar start, outlet capacities, local timezone, closures, demand coefficients, price schedules, supplier lead times, pack sizes, recipe yields and cost changes. Exclude wall-clock times from content hashes.
2. Build outlets, categories, dishes, ingredients, dated recipes, suppliers, stock policies and opening lots. Generate pseudonymous customers with revisit intervals, spending tendencies and dish preferences plus explicitly anonymous traffic.
3. Generate bookings ahead of service, with event types, confirmation or cancellation, expected attendance and dish portions constrained by capacity. Reserve stock for confirmed obligations. Derive purchase orders from demand history available then, reservations and safety stock. Receive actual quantities into priced, dated lots after lead times.
4. Advance by local time. Vary demand by weekday, season, opening hours, outlet and customer mix. Draw actual attendance on service day. Limit preparation by usable stock and kitchen capacity. Issue earliest-expiring lots and record actual yield. Track rejected demand separately from fulfilled sales.
5. Allocate served portions to orders and lines. Derive charges from prices, documented discounts and bounded linked credits. Bill delivered events through the same orders. Write raw spoilage and prepared discards separately, with plausible reasons and one matching cost path. Post dated overhead and event expenses from operational drivers.
6. Close each day with stock, batch, payment entitlement, guest, expense and reference checks. Persist the seed, configuration, code revision, dependency digest and content checksums. Repeat identical inputs to prove determinism. Change the seed to prove variation without breaking constraints.

B uses the same validated ingestion path as A. It never fills gaps in A, trains a public-source model or contributes to public totals. Select only one release for any chart, customer population, model, report or export. Display source kind and revision even on unavailable states.

## ETL acceptance boundary

The [operating guide](ETL.md) defines the immutable release policy. Both B profiles require exact pinned inventories and independent accounting validation. Never union profiles or repair a failing simulation. A1 supplies evidence only, including incomplete receipts and unresolved occurrences. Its source flags do not establish order status or credit treatment. A2 contributes observed product-days only. The [run report](PHASE_04_REPORT.md) separates source counts, quarantine, issues and physical targets.

## Analytical support

A1 reports accepted receipt counts, accepted item row counts and headers with no original item rows. The 501,163 quarantines, unresolved references, possible repeats, missing items, subtotal differences and ambiguous prices prevent certification of fulfilment, currency or costs. A2 sums observed daily servings only. Missing dates remain gaps. Zero observations remain measured zero. Each B profile requires its own reconciled committed import. The [matrix](ANALYTICS.md) describes coverage and missing inputs.

## Writable simulation boundary

The approved B-work-a8c70231b2443961 scope derives a separate identity from the pinned B-small manifest and its own dataset ID. Use the existing validation, stage, atomic promotion and reconciliation once. Reader coordinates still identify the original source rows. The local owner registers B-work separately. A1, A2, B-small and B-full remain independent immutable references. Neither the workspace nor its subsequent revisions are company evidence. No workspace HTTP import, startup registration, repeated seed or merged results. See [host setup](TESTING.md#operational-verification).

## Forecasting profiles

Use committed observations under one manifest, revision and extraction checksum. A1 has unlinked lines, missing items and unresolved money semantics. Its receipts do not establish complete item demand. A2 supports the single site and seven products, keeping unknown dates missing. Never infer prices or ingredient relationships. The B-small and B-work calendars cover only 28 days. Preserve them for restriction and isolation checks. The longer test workspace is disposable only.

B-full is a simulation. The [declared experiment](FORECASTING.md) covers all three outlets for volume and revenue, plus the first outlet's ordinary menu for material planning. Do not pool sources, editions, revisions, product and aggregate series, or horizons. No reference facts change when derived records are appended. No simulation represents actual company operations.

## Customer intelligence

A1 and A2 lack stable customer identity. B-small and B-work support separate descriptive analysis with insufficient seed days for the 180-day fit. B-full and B-chinar each run their own isolated 180-day customer segmentation evaluation ([Phase 09 report](PHASE_09_REPORT.md), [Phase 10 report](PHASE_10_REPORT.md)).

## Chinar 1-year client workspace & workbook (`B-chinar-513d6eeeaacf52`)

- **Coverage & origin**: `2025-12-01` through `2026-11-30` (365 completed days, random seed `20261220`, `623,362` total CSV/DB rows across 27 files) generated by `scripts/hospitality/chinar_simulate.py` and verified by `scripts/hospitality/chinar_validate.py`.
- **Menu provenance**: Grounded in 10 publicly verified dine-in items and prices retrieved from `https://www.chinarhospitality.com/dine-in` on `2026-12-20` (Mutton Seekh Kebabs ₹550, Chicken Kebabs ₹400, Chicken Leg Fry ₹300, Chicken Tikka Fry ₹300, Chicken Kanti ₹450, Fried Chicken ₹450, Mutton Kanti ₹600, Tabakmaaz ₹600, Paneer Pakoda Fry ₹350, Nadroo Monj ₹450) plus 18 Kashmir-inspired simulated dishes, 46 ingredients, 28 recipes, 10 suppliers, 1,500 pseudonymous guests (`C00001..C01500`), and 3 Pune kitchen outlets (`Chinar NIBM Flagship`, `Chinar Koregaon Kitchen`, `Chinar Baner Catering Hub`).
- **Reviewer workbook**: `artifacts/Chinar_Hospitality_Business_Data.xlsx` (`18,831,468` bytes, 30 worksheets including `README_Provenance`, `Data_Dictionary`, `Reconciliation_Summary`, and `Discounts_and_Refunds`) reconciled 1:1 against PostgreSQL via `artifacts/Chinar_Hospitality_Workbook_Manifest.json`.
- **Power BI star-schema exports (Phase 11)**: Analytical exports (`GET /exports/{export_table}`) and scoped `.zip` snapshots (`GET /reports/snapshot`) query PostgreSQL `v_bi_*` views scoped by `chinar.dataset_id` so the 30-sheet baseline workbook remains untouched while live revisions export clean star-schema CSVs with matching SHA-256 manifests and reconciliation totals.
- **Integrity boundary**: `B-chinar` is stored separately from `A1`, `A2`, `B-small`, `B-full`, and `B-work`. None of the generated figures claim to be private Chinar Hospitality financial or customer records.

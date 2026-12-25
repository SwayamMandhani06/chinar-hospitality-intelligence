# Phase 11 Report · Power BI Integration, Business Reporting & Analytical Exports

**Final Technical Verdict: PASS (persistent database upgraded to `0007_bi_reporting_views`; all automated backend, frontend, Playwright browser, schema, and `TmdlSerializer` checks passed; and interactive Power BI Desktop `2.161.851.0` opening, `chinar_reader` refresh, and live data across all `9` pages confirmed by user; manual Git publication pending).** No Phase 12 integration load testing, deployment, or post-Phase 12 audit has been performed.

[Power BI Setup Guide](POWER_BI_GUIDE.md) · [API Specification](API_SPEC.md) · [Security Boundaries](SECURITY_AND_PRIVACY.md) · [Traceability](TRACEABILITY.md) · [Phase Status](PHASE_STATUS.md)

## 1. Regression, Offline Font Licensing & Reproducibility Fixes

1. **Offline Self-Hosted Font Assets & Licensing**: Switched [frontend/app/layout.tsx](../frontend/app/layout.tsx) from `next/font/google` to `next/font/local` referencing `8` WOFF2 font files committed under `frontend/app/fonts/` (`cormorant-garamond-500-italic.woff2`, `500`, `600`, `700`; `plus-jakarta-sans-400`, `500`, `600`, `700`), eliminating network dependence during `npm run build`. Recorded **SIL Open Font License Version 1.1 (OFL-1.1)** attribution in [frontend/app/fonts/LICENSE.txt](../frontend/app/fonts/LICENSE.txt):
   - *Cormorant Garamond*: Copyright 2015 The Cormorant Project Authors (Christian Thalmann / Catharsis Fonts), SIL OFL 1.1.
   - *Plus Jakarta Sans*: Copyright 2020 The Plus Jakarta Sans Project Authors (Gumpita Rahayu / Tokotype), SIL OFL 1.1.
2. **Baseline Manifest & Requirements Invariance**: Kept `backend/requirements.txt` (`f3958e684521bf52e42ddc3a7255f45420f98b965be6fd1fc81bcc88b85aeb08`) identical to Phase 10 and placed PDF/imaging reporting packages (`reportlab==4.4.1`, `pillow==13.0.0`, `chardet==7.8.0`) in [backend/requirements-etl.txt](../backend/requirements-etl.txt) (inherited by `requirements-forecast.txt` in CI). Verified deterministic dataset generation and pinned manifest identity checks without altering `B-chinar-513d6eeeaacf52` `manifest_hash`.
3. **Migration Head Alignment**: Updated [backend/app/etl/storage.py](../backend/app/etl/storage.py), [scripts/api_data.py](../scripts/api_data.py) (`--upgrade` option added for `chinar_owner`), [test_schema.py](../backend/tests/test_schema.py), and [test_storage.py](../backend/tests/test_storage.py) to `0007_bi_reporting_views`.

## 2. Power BI Analytical SQL Model (`0007_bi_reporting_views`) & Editable PBIP Project

- Implemented 19 `WITH (security_invoker = true)` views in [0007_bi_reporting_views.sql](../backend/alembic/versions/0007_bi_reporting_views.sql):
  - **6 Dimensions**: `v_bi_dim_dataset`, `v_bi_dim_outlet`, `v_bi_dim_category`, `v_bi_dim_dish`, `v_bi_dim_ingredient`, `v_bi_dim_date` (+ runtime-only `v_bi_dim_customer`).
  - **10 Non-Private Fact Views + 1 Reconciliation View**: `v_bi_fact_sales_orders` (order grain), `v_bi_fact_sales_lines` (dish line grain), `v_bi_fact_inventory_lots` (lot valuation & expiry grain), `v_bi_fact_inventory_movements` (signed movement ledger grain), `v_bi_fact_catering_events` (event economics grain), `v_bi_fact_waste` (`cost_numerator / cost_denominator / 100000` INR conversion), `v_bi_fact_expenses`, `v_bi_fact_shrinkage`, `v_bi_fact_forecasts`, `v_bi_fact_customer_segments` (aggregate RFM clusters only), and `v_bi_reconciliation_summary` (+ runtime-only `v_bi_fact_customer_rfm`).
- **Privacy & Role Isolation**: [0007_bi_reporting_views.py](../backend/alembic/versions/0007_bi_reporting_views.py) grants `SELECT` to `chinar_reader` on the 17 public BI views plus non-PII `model_run`, `forecast_run`, and aggregate `segment_run`, while leaving `v_bi_dim_customer`, `v_bi_fact_customer_rfm`, `customer`, and `segment_assignment` blocked (`psycopg.errors.InsufficientPrivilege` verified in `test_reports.py`).
- **Complete Editable PBIP / PBIR / TMDL Project (`powerbi/`)**:
  - [powerbi/Chinar_Hospitality_Analytics.pbip](../powerbi/Chinar_Hospitality_Analytics.pbip), `powerbi/Chinar_Hospitality_Analytics.SemanticModel/`, and `powerbi/Chinar_Hospitality_Analytics.Report/` generated deterministically by [scripts/hospitality/powerbi_pbip.py](../scripts/hospitality/powerbi_pbip.py).
  - **Semantic Model (TMDL)**: `database.tmdl` (`compatibilityLevel: 1606` as upgraded by Power BI Desktop `2.161.851.0`; generator baseline `1567`), `en-IN` `model.tmdl`, `expressions.tmdl` (`PgHost`, `PgDatabase`, `DatasetScope`, dual `ConnectionMode = "PostgreSQL" | "SnapshotFolder"`, `SnapshotFolder`, allowlisted `LoadChinarTable`), `25` core star-schema relationships + `19` Desktop auto-date relationships (`44` total in `relationships.tmdl`), `17` view tables + `_Measures` + Desktop auto-date tables, and `66` DAX measures covering `K01`–`K34` + reconciliation variance checks + `Simulated Data Disclosure` in `_Measures.tmdl` & [powerbi/Chinar_Measures.dax](../powerbi/Chinar_Measures.dax). Power BI Desktop `.pbi/` cache/settings directories (`cache.abf`, `localSettings.json`, `editorSettings.json`) are excluded from both Git (`.gitignore`) and portable snapshot `.zip` exports (`backend/app/reports/service.py`).
  - **Report Definition (PBIR `4.0` / `report/3.1.0`)**: `11` pages (`9` main interactive pages: **Executive Overview**, **Sales and Revenue**, **Menu Performance**, **Profitability**, **Inventory and Procurement**, **Catering Analytics**, **Food Waste**, **Demand Forecasting**, and **Customer Intelligence**; plus **Dish Drill-Through** on `v_bi_dim_dish[dish_name]` with a native `Back` `actionButton` and **Chinar KPI Tooltip**), `149` non-overlapping visuals at `1280×720` (including an in-canvas horizontal `pageNavigator` bar on every visible page, synced Date/Outlet/Channel slicers, custom Chinar theme at `StaticResources/RegisteredResources/Chinar_Theme.json`, and concise simulated-data disclosure footers).
  - **Official Microsoft Schema & TMDL Deserializer Validation**: All `168` generated JSON files validated with `total_errors = 0` against official Microsoft Fabric/Power BI JSON schemas (`pbipProperties/1.0.0`, `platformProperties/2.0.0`, `semanticModel/definitionProperties/1.0.0`, `report/definitionProperties/2.0.0`, `versionMetadata/1.0.0`, `report/3.1.0`, `pagesMetadata/1.0.0`, `page/2.0.0`, `visualContainer/2.5.0`, `visualConfiguration/2.2.0`, `semanticQuery/1.3.0`, `formattingObjectDefinitions/1.4.0`, `filterConfiguration/1.2.0`). Resolved TMDL `model.tmdl` `ref table` / `ref expression` column-`0` formatting (`InvalidLineType: Unexpected line type: ReferenceObject!`), multi-line `LoadChinarTable` and DAX measure indentation, `timestamptz` -> `type datetimezone` Power Query mapping, `v_bi_fact_forecasts` `"day"` key fallback, `v_bi_fact_customer_segments` `mean[0..2]` / `coverage.registered` extraction, and PostgreSQL optimizer pull-up via `OFFSET 0` `CROSS JOIN LATERAL` in `LoadChinarTable` (reducing `v_bi_fact_sales_orders` from `4+` minutes to `87.1 ms` and returning `7,816` waste, `374` forecast, and `2` segment cluster rows in fresh `chinar_reader` sessions). Verified full semantic model folder deserialization via installed **Power BI Desktop `2.161.851.0`**'s `Microsoft.PowerBI.Tabular.dll` (`TmdlSerializer.DeserializeDatabaseFromFolder`: `18` tables, `66` measures, `25` resolved relationships, `6` expressions, `0` errors), followed by user-confirmed live Power BI Desktop opening and `chinar_reader` refresh across all `9` pages.

## 3. Web Reports Hub, Multi-Page PDF, CSV & Portable Power BI Package

- **Backend ([backend/app/reports/](../backend/app/reports/))**:
  - `GET /api/v1/datasets/{id}/reports/preview`: Authoritative `ReportPreview` across 7 reports (`executive`, `sales_profitability`, `inventory_procurement`, `catering`, `waste`, `customers`, `forecasting`) using shared `analytics`, `operations`, `customers`, and `forecast` services under `REPEATABLE READ` + `has_permission("export")`.
  - `GET /api/v1/datasets/{id}/reports/business`: Multi-page `reportlab==4.4.1` PDF (`Page X of Y`, Chinar logo, Indian rupee formatting via system TTF with `"INR "` fallback, vector charts, wrapped tables with repeating headers, generation timestamp, dataset revision, concise simulated-data disclosure).
  - `GET /api/v1/datasets/{id}/exports/{export_table}`: Streams full unpaginated filtered CSVs across 11 allowlisted non-private `v_bi_*` views with OWASP formula-injection neutralization (`safe_excel_text`); rejects non-allowlisted/private tables (`422`) and unauthenticated callers (`401`).
  - `GET /api/v1/datasets/{id}/reports/snapshot`: Downloads `Chinar_PowerBI_Snapshot_rev{N}.zip` bundling 17 filtered star-schema CSVs inside `data/`, the complete editable `powerbi/Chinar_Hospitality_Analytics.pbip` + `.Report/` + `.SemanticModel/` project pre-configured with `ConnectionMode = "SnapshotFolder"`, standalone `powerbi/` templates, and `manifest.json` (SHA-256 hashes + reconciliation totals).
- **Frontend ([frontend/app/reports.tsx](../frontend/app/reports.tsx), [frontend/lib/dashboard.ts](../frontend/lib/dashboard.ts), [frontend/app/page.tsx](../frontend/app/page.tsx))**:
  - Integrated `Reports` into sidebar navigation (`Workspace`), wired report tabs, live KPI/chart/table preview, and download controls (`Download PDF Report`, `Power BI Package (.zip)`, `Excel Workbook (.xlsx)`, and 11-table `Export Full CSV`).

## 4. Cross-Platform KPI Reconciliation

Verified 6-decimal parity between `B-chinar-513d6eeeaacf52` `artifacts/Chinar_Hospitality_Workbook_Manifest.json` (`30`-sheet Excel workbook) and PostgreSQL analytics API (`/overview` on `2025-12-01`–`2026-12-01`), plus 6-decimal `v_bi_reconciliation_summary` = `/overview` = Power BI ZIP CSV `net_revenue` = `/reports/preview` parity on disposable and persistent PostgreSQL:

| Metric | Workbook (`Chinar_Hospitality_Business_Data.xlsx`) | PostgreSQL / FastAPI (`B-chinar`) | Variance |
| --- | --- | --- | --- |
| Gross Sales (`K01`) | `₹4,17,13,170.00` | `41713170.000000` | `0.00` |
| Discounts (`K30.discount`) | `₹20,64,117.00` | `2064117.000000` | `0.00` |
| Refunds (`K30.refund`) | `₹3,10,375.25` | `310375.250000` | `0.00` |
| Net Revenue (`K03`) | `₹3,93,38,677.75` | `39338677.750000` | `0.00` |
| Completed Orders (`K04`) | `19,963` | `19963` | `0` |
| Cancelled Orders (`K30.cancelled`) | `457` | `457` | `0` |
| Served COGS (`K07`) | `₹1,16,49,002.74` | `11649002.736114` | `0.00` (rounded) |
| Gross Profit (`K08`) | `₹2,76,89,675.01` | `27689675.013886` | `0.00` (rounded) |
| Operating Expenses (`K33`) | `₹1,89,42,672.00` | `18942672.000000` | `0.00` |
| Waste Cost (`K13`) | `₹15,77,951.39` | `1577951.394806` | `0.00` (rounded) |
| Inventory Shrinkage | `₹1,576.98` | `1576.980450` | `0.00` (rounded) |
| Operating Profit (`K10`) | `₹71,67,474.64` | `7167474.638630` | `0.00` (rounded) |

## 5. Git Working Tree Reconciliation

Reconciled against `git status --porcelain=v1 -uall`:
- **Modified tracked files (`26`)**: `.gitignore`, `README.md`, `backend/app/etl/storage.py`, `backend/app/main.py`, `backend/requirements-etl.txt`, `backend/tests/test_schema.py`, `backend/tests/test_storage.py`, `docs/API_SPEC.md`, `docs/ARCHITECTURE.md`, `docs/DASHBOARD.md`, `docs/DATABASE_SCHEMA.md`, `docs/DATASET_STRATEGY.md`, `docs/DECISIONS.md`, `docs/DEMO_PLAN.md`, `docs/PHASE_STATUS.md`, `docs/SECURITY_AND_PRIVACY.md`, `docs/TESTING.md`, `docs/TRACEABILITY.md`, `frontend/app/layout.tsx`, `frontend/app/page.tsx`, `frontend/app/workspace.css`, `frontend/e2e/dashboard.spec.ts`, `frontend/e2e/layout.spec.ts`, `frontend/lib/dashboard.ts`, `frontend/tests/dashboard.test.tsx`, `scripts/api_data.py`.
- **Intended untracked Phase 11 files (`241` total)**:
  - `frontend/app/fonts/` (`9` files): `8` SIL OFL 1.1 `.woff2` web font binaries + `frontend/app/fonts/LICENSE.txt`.
  - `powerbi/` (`218` files; `.pbi/` excluded via `.gitignore`): Complete `Chinar_Hospitality_Analytics.pbip`, `.Report/` (`11` pages, `149` visuals, theme/static resources), `.SemanticModel/` (`17` view tables + `_Measures` + Desktop auto-date tables, `relationships.tmdl`, `expressions.tmdl`, `model.tmdl`, `database.tmdl`, `diagramLayout.json`, `cultures/en-IN.tmdl`), and standalone `.dax`/`.tmdl`/`.json`/`.pq` files.
  - Other Phase 11 deliverables (`14` files): `backend/alembic/versions/0007_bi_reporting_views.{py,sql}`, `backend/app/reports/{__init__,csv_export,pdf,router,schemas,service}.py`, `backend/tests/{test_powerbi_pbip,test_reports}.py`, `docs/{PHASE_11_REPORT,POWER_BI_GUIDE}.md`, `frontend/app/reports.tsx`, `scripts/hospitality/powerbi_pbip.py`.
- **Excluded pre-existing local instruction files (`2`)**: `frontend/AGENTS.md` and `frontend/CLAUDE.md` (untouched and excluded from publication).

## 6. Verification Results & Phase 12 Investigation Items

- **User-Confirmed Persistent Windows & Power BI Desktop Verification (`exit 0`)**:
  - Persistent `chinar_dev` upgraded cleanly to `0007_bi_reporting_views`; PostgreSQL `17.12` healthy; all `279`+ backend tests, `16` frontend tests, and all `4` Playwright browser tests (persistent + disposable dashboard workflows, preview/PDF/CSV/Power BI Snapshot downloads) passed; all `6` dataset releases, `224` forecasting runs, and customer segmentation artifacts preserved; and live Power BI Desktop `2.161.851.0` `chinar_reader` refresh across all `9` pages confirmed by user.
  - **Recorded Phase 12 Performance Investigation Items**:
    1. **Initial inventory reorder latency**: `13.7 seconds` observed during live persistent verification — record and investigate query plan / materialization / index selectivity in Phase 12.
    2. **Initial KPI reconciliation execution time**: `~7 seconds` observed on cold initial reconciliation — investigate SQL aggregation / view plan execution in Phase 12.
- **Post-Final-Edit Automated Verification (`validate_pbip_schemas.py` + `TmdlSerializer` + `.\scripts\verify_database.ps1 -Existing`)**:
  - Official Microsoft JSON Schema validation (`168` PBIP/PBIR JSON files): `total_errors = 0` (exit `0`); `TmdlSerializer.DeserializeDatabaseFromFolder` (`Microsoft.PowerBI.Tabular.dll`): `CLEAN_TOM_VERIFIED 18 66 6` (`0` errors).
  - Full backend Pytest (`282 passed` including `test_powerbi_pbip.py` & `test_reports.py`), `pip check`, `ruff check . ../scripts`, `alembic heads`, frontend ESLint (`0` warnings), TypeScript (`tsc --noEmit`), `16 passed` Vitest, Next.js `16.3.4` offline build, `check_stack.py --launch --verify-only` (`2 passed` Playwright), and clean `git diff --check` / `git diff --cached --check`.
- **Manual Git Publication Gate**: Pending explicit review & manual staging/commit/push via Windows PowerShell (`AGENTS.md`).

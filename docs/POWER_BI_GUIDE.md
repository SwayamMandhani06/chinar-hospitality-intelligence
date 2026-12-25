# Chinar Hospitality Intelligence — Power BI Setup & Analytics Guide

## 1. Architecture Overview

Chinar Hospitality Intelligence separates operational OLTP writes from analytical BI reads through a strict star-schema SQL layer defined in [0007_bi_reporting_views.sql](../backend/alembic/versions/0007_bi_reporting_views.sql) and delivered as an editable **Power BI Project (PBIP + PBIR + TMDL)** at [Chinar_Hospitality_Analytics.pbip](../powerbi/Chinar_Hospitality_Analytics.pbip):

- **Restricted Read-Only Database Role**: Power BI connects using `chinar_reader`, which has `SELECT` privilege only on the 17 non-private analytical `v_bi_*` views (all created `WITH (security_invoker = true)` so PostgreSQL Row-Level Security remains active).
- **Privacy Boundary**: Customer-level pseudonym views (`v_bi_dim_customer`, `v_bi_fact_customer_rfm`) remain restricted to `chinar_app` only and are never exposed to `chinar_reader`, TMDL tables, or Power BI CSV/ZIP exports. Customer metrics in Power BI consume aggregate cluster rows (`v_bi_fact_customer_segments`).
- **Double-Counting Prevention**:
  - Order counts, Net Revenue, Discounts, Refunds, and Order AOV read at order grain from `v_bi_fact_sales_orders`.
  - Dish quantities, dish margins, and category mix read at line grain from `v_bi_fact_sales_lines`.
  - Fact-to-fact joins are prohibited; cross-filtering flows one-directionally (`Single`) across 25 modeled star-schema relationships in `relationships.tmdl`.

## 2. Deliverable Project & Supporting Files

| Artifact | Purpose |
| :--- | :--- |
| [powerbi/Chinar_Hospitality_Analytics.pbip](../powerbi/Chinar_Hospitality_Analytics.pbip) | Primary Power BI Project entry point (`File → Open report` in Power BI Desktop) |
| `powerbi/Chinar_Hospitality_Analytics.SemanticModel/` | Complete TMDL semantic model (`database.tmdl` compat `1567`, `en-IN` `model.tmdl`, dual-mode `expressions.tmdl`, `25` relationships in `relationships.tmdl`, `17` `v_bi_*` star tables in `tables/*.tmdl`, and `66` measures covering `K01`–`K34` in `_Measures.tmdl`) |
| `powerbi/Chinar_Hospitality_Analytics.Report/` | Complete PBIR `4.0` / `report/3.1.0` report definition containing `11` pages (`9` interactive analytical pages, `Dish Drill-Through`, and `Chinar KPI Tooltip`), `149` non-overlapping visuals (including in-canvas `pageNavigator` bar and `actionButton` Back navigation), synced Date/Outlet/Channel slicers, and custom Chinar theme (`StaticResources/RegisteredResources/Chinar_Theme.json`) |
| [powerbi/Chinar_Theme.json](../powerbi/Chinar_Theme.json) | Custom Chinar JSON theme (warm ivory `#F5F1E8`, porcelain `#FFFDFA`, deep burgundy `#702B3B`, espresso `#211C1A`, antique brass `#B49A70`, muted sage `#577568`, tabular numeric & editorial font classes) |
| [powerbi/Chinar_DataModel.tmdl](../powerbi/Chinar_DataModel.tmdl) | Standalone reference TMDL specification |
| [powerbi/Chinar_Measures.dax](../powerbi/Chinar_Measures.dax) | Complete DAX measure library covering `K01`–`K34`, plus `Recon Net Revenue Variance (INR)` and `Recon Operating Profit Variance (INR)` cross-checks |
| [powerbi/queries/chinar_postgres.pq](../powerbi/queries/chinar_postgres.pq) & [chinar_snapshot_package.pq](../powerbi/queries/chinar_snapshot_package.pq) | Standalone Power Query `M` templates mirroring `LoadChinarTable` in `expressions.tmdl` |
| [scripts/hospitality/powerbi_pbip.py](../scripts/hospitality/powerbi_pbip.py) | Deterministic Python generator rebuilding all PBIP, PBIR, and TMDL project files cleanly |

## 3. Built-In Report Pages (`9` Main Pages + Drill-Through + Tooltip)

Every main page includes an interactive top `pageNavigator` pill strip styled in Chinar Porcelain/Burgundy, synced Date (`v_bi_dim_date[month_label]`) and Kitchen Outlet (`v_bi_dim_outlet[outlet_name]`) dropdown slicers, KPI cards, interactive charts, and tabular ledgers:

1. **Executive Overview (`execOverview`)**: KPI row (`[Net Revenue (INR)]`, `[Completed Orders]`, `[Average Order Value (INR)]`, `[Operating Profit (INR)]`, `[Operating Margin %]`), monthly Revenue & Operating Margin combo trend, Restaurant vs. Catering revenue donut, Dish revenue leaders bar chart (right-click drill-through enabled), and Outlet Executive & Reconciliation Summary table (`[Recon Net Revenue Variance (INR)]`).
2. **Sales and Revenue (`salesRevenue`)**: `Gross Sales`, `Discounts`, `Posted Refunds`, `Net Revenue`, `Orders`, and `MoM Growth` KPI cards, Sales Channel slicer, daily Net Revenue & Order Volume combo chart, Net Revenue by Channel & Segment clustered column chart, Weekday × Service Hour Heatmap matrix, and Monthly Sales Breakdown table.
3. **Menu Performance (`menuPerformance`)**: Dish Portions, Net Revenue, Served COGS, Gross Profit, and Gross Margin % KPI cards, Menu Category slicer, Dish Ranking bar chart, Dish Revenue vs. Gross Margin % scatter plot, Category Revenue vs. Gross Profit chart, and Menu Engineering Ledger (right-click any dish → **Drill through → Dish Drill-Through**).
4. **Profitability (`profitability`)**: `Net Revenue`, `Served Food Cost`, `Gross Profit`, `Operating Expenses`, `Operating Profit`, and `Food Cost %` cards, Gross/Operating Margin & Food Cost % line trend, Operating Profit waterfall bridge by Kitchen Outlet, Expense Breakdown bar chart, and Consolidated Outlet P&L Reconciliation table.
5. **Inventory and Procurement (`inventoryProcurement`)**: Closing Stock Value, Closing Qty, Usable Qty, Expired Qty, Usable Share %, and Production Issue Value cards, Material Kind slicer, Closing Stock Valuation bar chart, Movement & Production Issue column chart, and Stock Lot Valuation, Expiry & Turnover Ledger.
6. **Catering Analytics (`cateringIntelligence`)**: Delivered Events, Billed Revenue, Direct Event Cost, Contribution, Contribution Margin, and Revenue / Guest cards, Event Type slicer, monthly Catering Revenue/Contribution/Margin % combo chart, Revenue vs. Direct Cost by Event Type bar chart, and Catering Events Economics & Guest Attendance Detail table.
7. **Food Waste (`foodWaste`)**: Waste Incidents, Total Waste Cost, Raw Disposal Cost, Prepared Discard Cost, and Waste % of Net Revenue cards, Loss Stage slicer, Food Waste Pareto bar chart by Reason, monthly Raw vs. Prepared Waste line trend, and Waste Incident Detail table.
8. **Demand Forecasting (`demandForecasting`)**: Active Forecast Series, Projected Revenue Total, Projected Portions Total, and Realized Net Revenue cards, Forecast Target slicer, Active Revision Projected Revenue Horizon line chart by Outlet, Projected Dish Demand bar chart, and Forecast Horizon Detail table.
9. **Customer Intelligence (`customerIntelligence`)**: Segmented Guests, Segmented Revenue, Avg Recency (Days), Avg Frequency, and Avg Spend / Guest cards (powered exclusively by `v_bi_fact_customer_segments`), Aggregate Customer Cluster Revenue Distribution column chart, Average Spend by Segment bar chart, and Aggregate RFM Cluster Profiles table.
10. **Dish Drill-Through (`dishDrillthrough`, hidden in view mode)**: Right-click any dish in **Executive Overview** or **Menu Performance** → **Drill through → Dish Drill-Through** for dish-scoped KPI cards, outlet & monthly charts, line audit table, and an interactive `← Return to Report` `actionButton`.
11. **Chinar KPI Tooltip (`tooltipSummary`, hidden tooltip page)**: Hover KPI cards across report pages to inspect `[Net Revenue (INR)]`, `[Gross Profit (INR)]`, `[Operating Profit (INR)]`, `[Food Waste Cost (INR)]`, and `[Completed Orders]`.

## 4. Exact Steps — Opening in Power BI Desktop, Credentials, Refresh & Saving `.pbix`

### Option A — Live PostgreSQL Connection (`chinar_reader`)

1. Ensure PostgreSQL `17.12` (`chinar-intelligence-postgres-1`, port `5433`) is running with migration `0007_bi_reporting_views` applied (`.\.venv\Scripts\python.exe -m scripts.api_data --upgrade`).
2. Launch **Power BI Desktop** (March 2024 or later with PBIP/PBIR preview enabled if prompted in *File → Options and settings → Options → Preview features → Store reports using enhanced metadata format (PBIR)* and *Power BI Project (.pbip) save option*).
3. Open [Chinar_Hospitality_Analytics.pbip](../powerbi/Chinar_Hospitality_Analytics.pbip) via **File → Open report → Browse reports**. Because PBIP projects store metadata without cached rows, visuals display `(Blank)` until the first **Refresh**.
4. Verify parameters under **Home → Transform data → Edit parameters** (`ConnectionMode = PostgreSQL`, `PgHost = 127.0.0.1:5433`, `PgDatabase = chinar_dev`, `DatasetScope = B-chinar-513d6eeeaacf52`).
5. Ensure your PostgreSQL `chinar_reader` role has login enabled with a private password if it was created `NOLOGIN` (`ALTER ROLE chinar_reader WITH LOGIN PASSWORD '<private-password>';`), then click **Home → Refresh**:
   - When Power BI prompts for PostgreSQL credentials, choose **Database** authentication and sign in as `chinar_reader` (never `postgres`, `chinar_owner`, or `chinar_app`).
   - If encryption negotiation prompts on local Docker PostgreSQL without SSL, accept unencrypted loopback connection in **Data source settings → Edit Permissions → Uncheck "Encrypt connections"** only for `127.0.0.1:5433`.
   - Accept native database query execution when prompted by Power BI (`LoadChinarTable` uses allowlisted view names and parameterized `set_config('chinar.dataset_id', @scope, false)`).
6. Inspect all `9` visible report pages via the top **Page Navigator** bar, test slicers, hover KPI tooltips, test right-click **Dish Drill-Through**, and confirm `[Recon Net Revenue Variance (INR)]` equals `₹0.00`.
7. To test live synchronization after an operational write: log in to the web app (`http://127.0.0.1:3001`), add a valid sales order, return to Power BI Desktop, click **Home → Refresh**, and confirm updated totals match the PostgreSQL view and web analytics.
8. Save the compiled report archive via **File → Save As** (`Power BI report files (*.pbix)`), e.g., `artifacts\Chinar_Hospitality_Analytics.pbix` (do not commit generated `.pbix` binaries to Git unless explicitly authorized).

### Option B — Portable Offline Snapshot Package (`.zip`)

1. Log in to Chinar Intelligence (`http://127.0.0.1:3001`), open **Reports**, choose the desired date range and outlet, and click **Power BI Package (.zip)**.
2. Extract `Chinar_PowerBI_Snapshot_rev<N>.zip` to a local directory (for example, `D:\ChinarExports\Snapshot_rev1`). Inside the extracted folder:
   - `data/` holds the `17` filtered star-schema CSVs.
   - `powerbi/Chinar_Hospitality_Analytics.pbip` is pre-configured with `ConnectionMode = "SnapshotFolder"` in `expressions.tmdl`.
   - `manifest.json` records SHA-256 checksums and `reconciliation_summary`.
3. Open `powerbi\Chinar_Hospitality_Analytics.pbip` from the extracted folder in Power BI Desktop.
4. Click **Home → Transform data → Edit parameters**, set `SnapshotFolder` to the exact extracted `data` directory path (`D:\ChinarExports\Snapshot_rev1\data`), click **OK**, and click **Apply changes**.
5. Verify `[Recon Net Revenue Variance (INR)] = ₹0.00` against `manifest.json` and save an offline `.pbix` via **File → Save As** if required for college demonstration.

## 5. Schema Validation, Refresh & Manual Desktop Boundaries

- **Microsoft Schema & TMDL Compliance**: All `168` generated JSON files validate with `0` errors against Microsoft's official Fabric/Power BI JSON schemas (`page/2.0.0`, `visualContainer/2.5.0`, `semanticQuery/1.3.0`), and the semantic model deserializes cleanly (`18` tables, `66` measures, `25` resolved relationships, `6` expressions, `0` errors) through Power BI Desktop `2.161.851.0`'s `Microsoft.PowerBI.Tabular.dll` (`TmdlSerializer.DeserializeDatabaseFromFolder`).
- **Refresh Behavior**: `LoadChinarTable` uses an `OFFSET 0` `CROSS JOIN LATERAL` optimization fence so PostgreSQL sets `chinar.dataset_id` before evaluating row-level security while preserving constant `dataset_id` index scans (`87.1 ms` on `v_bi_fact_sales_orders`). Power BI uses scheduled or manual **Refresh** in Power BI Desktop (or On-Premises Data Gateway in Power BI Service) — this is **not** unauthenticated real-time streaming.
- **Desktop Verification**: User-confirmed live opening and `chinar_reader` refresh across all `9` pages in Power BI Desktop `2.161.851.0`. Saved `.pbix` binaries remain local artifacts outside Git.

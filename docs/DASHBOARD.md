# Dashboard contract

Signed-in administrators access one unified, writable Chinar Hospitality & Catering business workspace (`B-chinar-513d6eeeaacf52`) through an `HttpOnly` session cookie (`POST /api/v1/auth/login`) and in-memory per-session CSRF protection (`X-CSRF-Token`). No manual 64-character bearer token entry or `/status` route appears in the client interface, and technical dataset identifiers (`A1`, `A2`, `B-small`, `B-full`, `B-work`) are removed from ordinary business screens. External Mendeley benchmarks (`A1`, `A2`) remain preserved and separated inside PostgreSQL.

| Module | Scoped contract under datasets/{dataset_id} | Requirements |
| --- | --- | --- |
| Overview | `insights`, `sales/trends`, `sales/menu`, `profitability`, `inventory/reorder`, `events`, `activity` | A01–03, G01–04 |
| Sales | `sales/trends`, `sales/menu`, `sales/peaks`, `records/sales-order`, `orders/{id}` | B01–06, G05 |
| Menu Performance | `sales/menu`, `profitability`, category/dish filters, margin scatterplot | B02, G05 |
| Profitability | `profitability` (total, outlet, segment, expense), P&L waterfall bridge | G01–05, B03 |
| Inventory | `inventory`, `inventory/movements`, `inventory/reorder`, `inventory/stockouts`, `purchases`, `records/supplier` | C01–07 |
| Catering | `events`, `records/event`, `events/{id}/result`, `events/{id}/plan` | D01–04 |
| Food Waste | `waste/analysis`, Pareto loss bars, raw & prepared disposition cohorts | E01–04 |
| Forecasting | `forecasts/capabilities`, `forecasts/history`, `forecasts`, `model-runs`, `forecasts/ingredients` | H01–04, H06–07 |
| Customers | `customers/summary`, `customers/rfm`, `customers/segments`, `customers/segments/history` | F01–04 |
| Records | Persistent forms (`orders/record`, `receipts`, `adjustments`, `waste`, `events`, `expenses`, `dishes`, `customers`, `suppliers`, `ingredients`, `imports/expenses`), live `.xlsx` export, record explorer | C, D, E, B05, I03–08 |
| Reports | Report Builder across 7 management modules (`executive`, `sales_profitability`, `inventory_procurement`, `catering`, `waste`, `customers`, `forecasting`), live KPI/chart/table preview, multi-page PDF download, full-scope CSV exports (11 BI views), live `.xlsx` workbook export, Power BI star-schema `.zip` package | J02, J03, J04, G01–05, N02, N07 |
| Settings | Active administrator session/RBAC summary, Warm Ivory / Midnight Espresso theme toggle, live `.xlsx` snapshot download | N02, N07, J01 |

## Operating guide

Sign in with administrator credentials created via [scripts/init_admin.py](../scripts/init_admin.py) (no localStorage credentials). Date controls default to the trailing 28 days of the active 1-year calendar (`2025-12-01` – `2026-11-30`) with quick presets (`7D`, `1M`, `3M`, `1Y`) and Kitchen / Segment filters. Submitting any operational form in `Records` commits atomically in PostgreSQL, clears stale read caches, bumps the workspace revision, marks derived forecast/segmentation runs stale, and immediately updates analytics.

## Client behaviour

`Session` in `frontend/lib/dashboard.ts` caches reads for 30 seconds keyed by `dataset_id`, `revision`, path, and canonical filters; concurrent views share active requests cleanly and abort on unmount. `DashboardShell` preserves the active `Records` tab across revision updates. Missing/null metrics remain labeled `"Unavailable"` rather than zero, and Indian currency grouping (`₹` / Lakh / Crore) strips redundant trailing zeros.

## Visual system & typography

- **Palette**: Warm Ivory (`#F5F1E8`) canvas, Porcelain (`#FFFDFA`) cards, Deep Burgundy (`#702B3B`), Espresso (`#211C1A`) sidebar & ink, Antique Brass (`#B49A70`), and Muted Sage (`#577568`); matched Midnight Espresso dark theme (`#130F0E` / `#1E1817`).
- **Branding**: English **Chinar · Hospitality & Catering Service** wordmark using the original Chinar emblem (`frontend/public/chinar-logo.png`, `frontend/app/brand.tsx`) paired with animated falling sketch Chinar leaves (`frontend/app/leaves.tsx`) on the home/login showcase and subtle ambient overview layer. Zero Devanagari script appears anywhere.
- **Typography**: `Cormorant Garamond` (display headings & wordmark), `Plus Jakarta Sans` (UI controls, lining tabular currency figures & analytics), and `JetBrains Mono` (identifiers & CSV syntax).
- **Charts & Motion**: Animated smooth spline `Sparkline` with interactive pointer hover tooltips, `Recharts` visualizations (`RevenueAreaChart` with period average line and delta tooltips, `ForecastSeriesChart`, vertical-gradient `GroupedBarComparison`, `MenuScatterChart`, `ProfitWaterfallChart`), staggered CSS horizontal rank bars, peak heatmaps, and cohort retention grids honoring `prefers-reduced-motion`.
- **Subtitles & Clutter Removed**: Generic subtitles, capability blurbs, and technical footnotes removed from login, overview, records, forecasting, customer, and settings surfaces while keeping numeric units, validation/error banners, and academic provenance disclosures intact.

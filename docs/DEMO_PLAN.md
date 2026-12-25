# Chinar Hospitality Intelligence · Reviewer Demonstration Plan

Live walkthrough against local PostgreSQL (`5433`), FastAPI (`8001`), and Next.js (`3001`) launched via `npm run dev` on the consolidated 1-year business workspace (`B-chinar-513d6eeeaacf52`, `2025-12-01` to `2026-11-30`). Keep public Mendeley datasets (`A1`, `A2`) and simulated business operations separated and transparently disclosed.

## Demonstration sequence

| Time | Live action | Evidence & reconciliation check |
|---|---|---|
| 1 min | Initialize admin (`scripts/init_admin.py`), sign in at `http://127.0.0.1:3001` | Verify HttpOnly cookie + CSRF session (`POST /api/v1/auth/login`) with no manual 64-char token UI and no `/status` link. |
| 2 min | Open `Overview`, toggle date presets (`7D`, `1M`, `1Y`) and Kitchen filter | Confirm net revenue `₹3.93 Cr` (`₹3,93,38,677.75` for 1Y) and `19,963` completed orders match `artifacts/Chinar_Hospitality_Business_Data.xlsx` `Reconciliation_Summary`. |
| 2 min | Inspect `Sales`, `Menu Performance`, and `Profitability` | Trace the 10 verified `chinarhospitality.com/dine-in` items alongside Kashmiri simulated dishes, revenue vs. margin matrix, and P&L waterfall (`Gross -> Net Revenue -> COGS -> OpEx -> Operating Profit`). |
| 2 min | Open `Inventory`, `Catering`, and `Food Waste` | Show FIFO lot valuations, `Reorder Thresholds` coverage, `119` delivered catering events, and raw/prepared waste breakdown (`K13`). |
| 2 min | Review `Forecasting` and `Customers` | Compare backtest MAE/WAPE against baselines, projected 7-day ingredient requirements (`K31`), and 180-day RFM `KMeans` customer clusters (`k=2`, `ARI=0.9822`). |
| 3 min | Use `Records` to submit a sales order, supplier/stock receipt, waste incident, or catering booking; open `Reports` | Confirm transactional persistence across browser refresh, increment of dataset `revision`, forecast/segmentation invalidation, live `.xlsx` export, multi-page PDF download, full-scope CSV export, and Power BI `.zip` star-schema snapshot matching PostgreSQL & Excel totals. |
| 1 min | Open `Settings` & Power BI offline package guide | Toggle Dark theme, inspect [POWER_BI_GUIDE.md](POWER_BI_GUIDE.md) / `powerbi/Chinar_Measures.dax` DAX & `Recon Net Revenue Variance (INR) = 0.00`. |

## Recovery and academic honesty

- **Startup**: Run `npm run dev` from repo root; if PostgreSQL is down, Compose brings up `chinar-intelligence-postgres-1` cleanly without touching existing data. Overview loads all 9 live API cards in `~1.55 s` locally.
- **Backup & Restore**: Logical `pg_dump -Fc` / `pg_restore` procedure rehearsed cleanly into isolated disposable PostgreSQL databases with verified KPI reconciliation ([Deployment & Backup Guide](DEPLOYMENT_READINESS.md)).
- **Disclosures**: All figures in `B-chinar-513d6eeeaacf52` and `Chinar_Hospitality_Business_Data.xlsx` are deterministically simulated (seed `20261220`) inspired by 10 publicly listed Chinar Hospitality menu prices—never claimed as private company financials. Public evaluation (`A1`/`A2`) remains isolated for independent research reproducibility.

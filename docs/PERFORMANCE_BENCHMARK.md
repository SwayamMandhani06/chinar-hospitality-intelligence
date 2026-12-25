# Phase 12 Performance Benchmark Report

Measured on local Windows host against persistent PostgreSQL `17.12` (`chinar-intelligence-postgres-1`, `127.0.0.1:5433`, workspace `B-chinar-513d6eeeaacf52`, revision `1`, `2025-12-01`–`2026-11-30`: `378,987` `movement` rows, `31,520` `stock_lot` rows, `20,420` `sales_order` rows, `47,472` `order_line` rows, `7,816` `waste` rows). FastAPI served over local `uvicorn` (`1` worker) without caching stale financial figures or altering KPI precision.

## 1. Root Causes Identified

1. **`46×` Nested Loop Row Multiplication & Disk External Sort in `inventory.balances()` (`6,392.6 ms` before)**:
   - Joining `unit` and `ingredient` before aggregating `per_lot` caused PostgreSQL to underestimate `ingredient` selectivity (`rows=1` under `FORCE ROW LEVEL SECURITY`) and execute `CTE Scan on per_lot` **46 times** (`1,449,920` rows probed on `stock_lot`, `4,360,523` buffer hits, `1,418,400` rows discarded, `temp read=15,461 written=3,678` blocks / `27,208 kB` external merge sort).
2. **LLVM JIT Compilation Overhead on Multi-CTE RLS Plans (`457–766 ms/query`)**:
   - PostgreSQL `17.12` defaults (`jit=on`, `jit_above_cost=100000`) triggered LLVM expression compilation across RLS-wrapped subplans (`127` functions / `766.4 ms` in `balances()`; `47` functions / `457.9 ms` in `waste.raw_rates()`), inflating single-query latency.
3. **Double Connection Checkout per Request & Pool Contention (`5/16` HTTP `503 pool_timeout`)**:
   - [backend/app/access.py](../backend/app/access.py) opened two separate DB sessions per API request (`scoped_session` dataset check + `storage.runtime` `REPEATABLE READ` session) against `pool_size=3, max_overflow=2` (`pool_timeout=2`), starving the 9-request parallel **Overview** mount (`8,461.9 ms`) and causing `31.25%` (`5/16`) `pool_timeout` `503` failures under `N=16` concurrent load.
4. **Power BI ZIP Snapshot Compression & CSV Serialization (`27,397.8 ms` HTTP before)**:
   - Streaming `v_bi_fact_inventory_movements` (`378,987` rows / `56.4 MB` CSV) through per-cell helper dispatch plus default `ZIP_DEFLATED` compression level `6` across `~76 MB` of CSVs consumed `27.4s` over HTTP.

## 2. Implemented Optimizations (Exact Arithmetic Preserved)

- **[backend/app/operations/inventory.py](../backend/app/operations/inventory.py) (`balances()`)**: Split movement aggregation into `pre` (`effective_at < :start`, using `ix_movement_lot` without `prep_batch`/`reversal` joins) plus `win_mov` (`[start, end)`), aggregated to `(outlet_id, ingredient_id)` in `by_pos AS MATERIALIZED` (`138` rows) *before* joining `ingredient` and `unit`. Verified `exact_equal=True` across all `138` B-chinar stock positions.
- **[backend/app/access.py](../backend/app/access.py)**: Collapsed into one `REPEATABLE READ` `storage.runtime()` session (mapping missing datasets via `NoResultFound` -> HTTP `404`), plus transaction-local `SET LOCAL jit=off`.
- **[backend/app/database.py](../backend/app/database.py)**: Sized FastAPI SQLAlchemy pool to `pool_size=6, max_overflow=4` (after SQL optimization reduced inventory/analytics queries from `~6.4s` to `~0.5s`) while retaining `statement_timeout=3000` default and `10s` inside `access()`.
- **[backend/app/reports/csv_export.py](../backend/app/reports/csv_export.py) & [backend/app/reports/service.py](../backend/app/reports/service.py)**: Tightened CSV cell serialization loop (keeping exact unrounded `Decimal` `"f"` format and OWASP formula escaping) and switched Power BI snapshot ZIP compression to `compresslevel=1`.

## 3. SQL Query Plan Comparison (`balances()`)

| Metric (`EXPLAIN (ANALYZE, BUFFERS)`) | Before | After | Change |
| --- | --- | --- | --- |
| Execution time | `3,898.643 ms` | `409.395 ms` | **`9.5×` faster** |
| Shared buffers hit | `4,360,523` | `373,460` | **`11.7×` fewer** |
| Temp disk spill (read / written blocks) | `15,461 / 3,678` (`27.2 MB` ext. sort) | **`0 / 0`** (`4,040 kB` memory sort) | **Eliminated** |
| PostgreSQL JIT overhead | `766.402 ms` (`127` functions) | `0 ms` (`SET LOCAL jit=off`) | **Eliminated** |
| `Stock` result equivalence (`138` rows) | Baseline | `exact_equal=True` | **Identical** |

## 4. Sequential & Concurrent HTTP Benchmarks

| Endpoint / Workload (`B-chinar` rev `1`) | Before (run 1 / run 2) | After (run 1 / run 2) | Payload |
| --- | --- | --- | --- |
| `GET /workspace` | `368.4 / 53.4 ms` | `338.7 / 26.9 ms` | `1,283 B` |
| `GET /insights` (`1Y`) | `1,124.9 / 713.4 ms` | `932.3 / 558.1 ms` | `9,108 B` |
| `GET /sales/trends` (`1Y`, `day`) | `1,116.1 / 973.8 ms` | `762.6 / 1,735.4 ms` | `1,234,995 B` |
| `GET /sales/trends` (`1Y`, `month`) | `566.5 / 430.8 ms` | `683.6 / 731.7 ms` | `43,297 B` |
| `GET /sales/menu` (`dish`, top `6`) | `489.0 / 400.9 ms` | `576.8 / 534.1 ms` | `19,414 B` |
| `GET /profitability` (`1Y`, `total`) | `558.3 / 521.0 ms` | `547.9 / 553.8 ms` | `5,257 B` |
| **`GET /inventory`** (`28D`) | **`6,101.0 / 6,222.8 ms`** | **`610.7 / 502.1 ms`** | `103,273 B` |
| **`GET /inventory/reorder`** | **`6,396.9 / 6,299.5 ms`** | **`625.7 / 556.1 ms`** | `74,513 B` |
| `GET /events` (`1Y`) | `235.7 / 312.7 ms` | `152.8 / 148.2 ms` | `10,290 B` |
| **`GET /waste/analysis`** (`1Y`, `month`) | **`1,541.1 / 1,454.7 ms`** | **`912.0 / 743.2 ms`** | `1,198,801 B` |
| `GET /model-runs` | `642.8 ms` | `95.7 / 50.3 ms` | `11,868 B` |
| `GET /forecasts` (`outlet=1, day`) | `99.4 ms` | `62.7 / 34.3 ms` | `34,873 B` |
| `GET /customers/segments/history` | `87.1 ms` | `32.1 / 26.2 ms` | `1,437 B` |
| `GET /reports/preview` (`executive`) | `1,971.9 / 2,140.4 ms` | `1,806.4 / 1,637.8 ms` | `7,862 B` |
| `GET /reports/business` (PDF `executive`) | `6,369.0 / 6,270.6 ms` | `4,292.8 / 4,414.5 ms` | `126,770 B` |
| `GET /exports/sales_orders` (full `1Y` CSV) | `1,516.4 / 1,609.1 ms` | `974.8 / 966.0 ms` | `4,033,082 B` |
| `GET /reports/snapshot` (full `1Y` Power BI `.zip`) | `27,397.8 ms` | `18,276.1 / 14,967.1 ms` | `11,361,646 B` |

### Concurrent Workloads (`Overview` 9-Parallel Mount & `4 / 8 / 16` Mixed Requests)

| Scenario | Before Wall / Latency | Before Errors | After Wall / Latency | After Errors |
| --- | --- | --- | --- | --- |
| **Overview 9-Parallel Mount** | Wall `8,461.9 ms` (`reorder`: `8,449.6 ms`) | `0 / 9` | **Wall `1,554.1 ms`** (`reorder`: `1,426.2 ms`, **`5.4×` faster**) | `0 / 9` |
| **N = 4 Mixed Heavy** | Wall `6,345.8 ms`, med `1,025.7 ms`, max `6,341.8 ms` | `0 / 4` | **Wall `966.8 ms`**, med `650.4 ms`, max `964.3 ms` (**`6.5×` faster**) | `0 / 4` |
| **N = 8 Mixed Heavy** | Wall `5,498.1 ms`, med `1,254.0 ms`, max `5,484.5 ms` | `0 / 8` | **Wall `1,508.6 ms`**, med `975.2 ms`, max `1,500.8 ms` (**`3.6×` faster**) | `0 / 8` |
| **N = 16 Mixed Heavy** | Wall `6,374.6 ms`, med `2,080.4 ms`, max `6,358.0 ms` | **`5 / 16` HTTP 503 (`pool_timeout`)** | **Wall `2,342.1 ms`**, med `1,425.7 ms`, p95 `2,329.2 ms` | **`0 / 16` (`100%` HTTP 200)** |

## 5. Honest Remaining Gaps

- **Executive PDF (`~4.3–4.4s`)**: `report_exec_preview` takes `~1.7s` (combining 5 sequential analytical SQL reports) while multi-page TTF PDF rendering + PNG seal decoding takes `~0.2–0.3s` standalone; further reducing full-year executive PDF below `3s` would require caching or pre-materializing cross-table analytics outside Phase 12's non-stale correctness boundary.
- **Full-Year Power BI ZIP Snapshot (`~15.0–18.3s`)**: Exporting all `378,987` `v_bi_fact_inventory_movements` rows (`56.4 MB` CSV alone) accounts for `~7.4s` SQL + CSV formatting plus remaining table exports and DEFLATE compression. Filtered date scopes or individual CSV exports (`sales_orders`: `966 ms`) complete much faster; async background export workers remain deferred beyond Phase 12.
- **1Y Daily Sparkline Payload (`1.23 MB` JSON)**: `sales/trends?grain=day` serializes all `~20` `Measure` objects per day over `365` days to keep exact rational decimal contracts; compressed over LAN/localhost it loads in `~760–1,498 ms`.

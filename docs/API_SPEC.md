# FastAPI contract

## Implemented operator routes

Use /api/v1 as the prefix. D below means /datasets/{dataset_id}. Only health and ready are anonymous API operations. Each row requires a bearer token, an enabled release and the database operator grant. [Access setup](SECURITY_AND_PRIVACY.md#local-operator-access) and [file protocol](ETL.md#http-preview-and-confirmation) apply. Development /openapi.json enumerates 69 unique paths and 71 HTTP method/path operations with exact field and enum schemas. All scoped routes implement N02, N03, N05, N07 and N09. See [evidence](PHASE_05_REPORT.md). A1 and B-full are CLI-only for promotion under the approved bounded import design; A2 and B-small support pinned CSV HTTP preview and confirmation. The A2 demand template is preview-only. The live A2 promotion and A1 CLI-to-HTTP verification passed on Windows using disposable PostgreSQL 17.12 and fictional source fixtures.

| Method and path | Request | Response and purpose | Requirements |
|---|---|---|---|
| GET /datasets | No parameters | Catalogue of up to five permitted registrations with latest committed time | I08 |
| GET D | Path only | Envelope for one registration and its capabilities | I08 |
| GET D/records/{resource} | Literal routes below with typed filters | Resource-specific Page of projected records | A02, N05 |
| GET D/imports | Page, id, status and UTC started_at range | ImportBatchPage with durable attempts | I07 |
| GET D/imports/{batch} | Positive batch ID | Detail with actor, action, fingerprints, duration, counts and reconciliation status | I05, I07 |
| GET D/imports/{batch}/issues | Page | Issues with file, sheet, row, field, severity and safe code | I05 |
| POST D/imports/preview | Mapping query and multipart files | Preview report, digest, attempt and optional token | I03, I04 |
| POST D/imports/{attempt}/commit | Confirmation JSON and Idempotency-Key | Receipt with original batch, attempt batch, revision, inserted business rows and status | I06, I07 |

| Release | Literal record paths | Purpose |
|---|---|---|
| Either B profile independently | outlet, category, dish, unit, ingredient, supplier, recipe, recipe-part | Reference and effective recipes |
| B | sales-order, order-line, refund, serving, coverage, rejected | Recorded orders, lines, credits, prices and unfulfilled requests |
| B | stock-policy, purchase, purchase-line, stock-lot, movement, adjustment, closing-control | Purchasing, receipts, ledger and controls |
| B | event, event-menu, reservation, prep-batch, waste | Booking, production and losses |
| B | customer, expense | Pseudonyms and recorded expenses by kind |
| A1 | outlet, receipt-observation, item-observation | Accepted evidence only |
| A2 | outlet, dish, daily-demand | Historical servings |

Capability keys use underscores, route names use hyphens. Every response carries request_id. Context gives the source, license, release, version, revision, date span, timezone, units, currency and limitations. The date span does not guarantee complete coverage. A null amount is unavailable or inapplicable. Decimal columns use strings. Simulated money is INR after ETL conversion except the exact waste fraction in milli-paise. Consult ingredient and unit references for quantities. A movement-linked loss is raw, a batch-linked loss is prepared. A null customer is anonymous.

Use id for a zero-or-one detail page. Follow order_id to lines and line_id to refunds. Use customer_id on sales-order for transaction history and expense kind for categories. GET filters depend on the projected fields. Positive IDs, enum status, kind, state or segment, and literal case-insensitive q on name, code or symbol are supported where documented in OpenAPI. Supply start inclusive and end exclusive together. OpenAPI identifies the date column, including service_date for events and business_date for orders. Simulated timestamp filters use India time.

Page accepts limit 1-200 (default 50), sort id or -id, optional revision and cursor. Repeat all filters unchanged with next_cursor until null. Empty pages have items [] and no next cursor. No expensive exact total. Signed cursors bind path, filters, revision and last ID. Restart or selection changes require a fresh page. Import history can gain attempts without a business revision. Missing batches return 404, unsupported filters or capabilities 422 and business reads before promotion 409. See the [seven analytical reads](#historical-analytics) for the Phase 06 additions.

## Service checks

| GET route | Success | Failure |
|---|---|---|
| `/api/v1/health` | 200 with `{"status":"ok"}` if FastAPI responds. No database call. | A transport failure means process health is unknown to the caller. |
| `/api/v1/ready` | 200 with `{"status":"ready"}` only after a fresh SQLAlchemy connection checkout and `SELECT 1` returning one. | 503 with code `DATABASE_UNAVAILABLE` for SQLAlchemy connectivity errors or failed probe. |

Both return `Cache-Control: no-store` and a generated `X-Request-ID`. Application errors carry code, safe message and request_id. Unexpected exceptions return a generic 500. CORS preflight rejection is handled separately by middleware. Swagger and OpenAPI are enabled only in development. Neither check reads business records or represents dataset availability. The local server uses http://127.0.0.1:8001 and the development OpenAPI title is Chinar Intelligence. See [live verification](PHASE_STATUS.md).

## Dataset conventions and planned extensions

- A read response carries dataset ID, kind, origin label, release, revision, source attribution, coverage, effective filters, as-of cutoff, timezone basis, metric version and request ID. Use ISO dates and offset-aware timestamps. For period queries require from and exclusive to. Allow only enumerated grains, sort fields, outlet, segment and resource filters defined by the [KPI contract](KPI_DEFINITIONS.md).
- Return each measure with ID, value, unit, currency where relevant, status, reason and evidence count. Amounts and ratios are decimal strings. Status is observed, simulated, forecast, estimated or unavailable, with source kind preserved independently. Unavailable values are null with a reason such as MISSING_COST, UNKNOWN_CURRENCY, INCOMPLETE_PERIOD, ZERO_DENOMINATOR, NO_IDENTITY or INSUFFICIENT_HISTORY. Unsupported filters fail visibly.
- Bind pagination cursors to scope, sort key, filters and revision. Default 50, maximum 200 proposed. Paginate detail independently from full-scope totals. A dashboard uses one overview snapshot or requests additional panels at its revision. Return conflict when the revision changes and refetch the entire selection. Do not silently mix revisions.
- Mutations require operator role, a scoped Idempotency-Key and expected revision. Same key and payload returns the original result, a changed payload conflicts. Public datasets allow approved source imports only, with no synthetic edits. Require an audit reason for corrections. No hard-delete endpoint.

## Business resource roadmap

| Method and route | Request and response intent | Delivery |
|---|---|---|
| GET `/overview` and `/insights` | K01–K13 as applicable, comparison intervals, rule IDs, supporting values, limitations and evidence links | 06 core, 07 operations |
| GET `/sales/trends`, `/sales/menu`, `/sales/peaks`, `/profitability` | Period and grain, category, dish or segment. Return series, contributions, refunds, cancellations, expense coverage and margin inputs. | 06 |
| GET or POST `/ingredients`, `/suppliers`, `/recipes`, `/purchases`, `/stock-policies` | List or create validated records. New recipe versions require effective date, yield and ingredient units. | 07 |
| POST `/receipts`, `/adjustments`, `/preparations`, `/servings`, `/waste`, `/expenses` | Submit linked lot, quantity, time, allocation and reason as applicable. Return affected IDs and one atomic revision. | 07 |
| GET `/inventory`, `/inventory/movements`, `/inventory/reorder`, `/waste/analysis` | Stock as of date, ledger, policy components, expiry, production, waste reason, trends and recommendation evidence | 07 |
| GET or POST `/events`, PATCH `/events/{id}`, GET `/events/{id}/plan` and `/events/{id}/result` | Booking fields, expected and actual attendance, state transitions, portions, reservation changes and event cost reconciliation | 07 |
| GET `/orders/{id}`, POST `/orders` and `/orders/{id}/refunds` | Redacted ticket detail, fulfilment with serving links or allocated posted credit. Validate event and batch state in one command. | 06 read, 07 write |
| GET `/model-runs`, `/model-runs/{id}`, `/forecasts`, `/forecasts/ingredients` | Target, series, origin, horizon, grain, baseline, fold summaries, model provenance, dated predictions and effective recipe links. Training is a controlled local command. | 08 |
| GET `/customers/summary`, `/customers/rfm` and `/customers/segments` | Window, pseudonymous summaries, identity coverage, preferences, cluster diagnostics and eligibility reasons | 09 |
| GET `/reports/business`, `/exports/{table}` and `/reports/snapshot` | Allowlisted PDF business report, safe analytical CSV and scoped Power BI package with manifest. Require matching revision and filters. | 11 |

## Error and state contract

An open order may receive individual serving allocations. Completion can instead supply remaining allocations atomically. Both paths use the same allocation key and capacity checks. Never reissue ingredients on sale. Reject cancellation of an already served order and use the credit workflow for a completed sale. An unserved cancelled booking releases reservations and retains any real production or loss postings.

Malformed request 400, missing authentication 401, unauthorized action 403, unknown or out-of-scope resource 404, revision or identity conflict 409, oversized payload 413, wrong file type 415, invalid schema or filters 422, unavailable dependency 503. Errors carry request ID, stable code and safe remediation without stack traces. A completed preview with invalid rows returns a reviewable invalid attempt and no commit token. A valid query with missing business evidence returns 200 with unavailable measures. Historical model runs remain inspectable, but stale predictions cannot be returned as current.

Test every resource family against OpenAPI schemas, forbidden scopes, revision races and a changed input. Validate UI parsing against the contract. Server-side download authorization is mandatory even if a control is hidden.

## Historical analytics

The seven GET routes below are relative to /api/v1/datasets/{dataset_id}. They require the same operator bearer, allowlist, runtime grant, forced RLS, active release and a committed receipt. Each accepts optional revision. Stale or uncommitted reads return 409. Unknown entities and inconsistent category membership return 404. Invalid or unsupported filters return 422. Existing error envelopes apply.

| Route | Parameters beyond shared dates and filters | Response |
|---|---|---|
| /overview | compare previous (default for B), month or year | Current KPIs and K06 baseline. Public observations only, without compare |
| /insights | Same comparison, B only | Direction, inputs and revision-bound evidence link when comparable |
| /sales/trends | grain day (default), week, month, quarter or year | Ordered clipped intervals |
| /sales/peaks | group hour (default), weekday, weekend or month_of_year | Observed groups with tied positive maxima marked where supported |
| /sales/menu | group dish (default) or category, rank quantity (default), revenue or gross_profit, limit 1 to 200 (default 50) | B only, competition ranks before limit, ID breaks ties |
| /profitability | group total (default), segment, outlet or expense | B only. Expense returns net charges by kind |
| /orders/{id} | Positive ticket ID and optional revision only | B only. Redacted header, posted concessions and serving totals per line, 413 above 200 lines |

Use start inclusive and end exclusive local ISO dates. A 1,100-day ceiling bounds daily responses while covering each pinned release. Dates must be between 1901 and the first day of 2100. B accepts outlet_id, segment (restaurant or catering), category_id and dish_id. Omitted status includes completed sales plus the separate cancellation count when attributable. Explicit completed omits cancellations. Cancelled alone selects order-date counts and excludes products, insights, menu and comparisons. Status, product, segment and peak selections suppress complete operating charges. Event-linked expenses are shown separately for catering. Expense groups require only dates, revision and optional outlet. Scope comparisons preserve all non-date selections.

Report carries context, request_id, filters, ordering, cutoff, metric_version, warnings, periods, optional comparison and insight, and truncation. Period carries key, label, clipped start and end, coverage, observed_days, peak and rank. Weekdays use ISO 1 through 7, hours 0 through 23 and months 1 through 12. Measures carry ID, decimal string or null, unit, status, reason and evidence count. Currency is in context. Read [semantics](ANALYTICS.md) before summing or ranking. A1 permits outlet selection only. A2 permits product selection by dish_id and excludes hour. Neither public source supports segment, category, status, comparison, ticket, financial or menu reads.

An example B-small request is GET /api/v1/datasets/B-a8c70231b2443961/sales/trends?start=2024-01-01&end=2024-01-29&grain=week&revision=1 with a local operator authorization header. Results vary with the selected persisted release. No token is shown.

## Operational intelligence

These operator GETs under /api/v1/datasets/{dataset_id} use [the operational matrix](OPERATIONS.md). Every call accepts optional revision. Filters are strict. Window means required start inclusive and end exclusive, up to 1,100 covered dates. Optional grain is total, day, week or month. Stock dates are inclusive local closes. All entity IDs are positive scoped keys.

| Path | Additional filters | Response |
|---|---|---|
| /inventory | Optional outlet_id, ingredient_id, start, as_of | Stock rows with lot, flow and valuation controls. Defaults to latest dataset movement and source start |
| /inventory/movements | Window, grain, outlet_id, ingredient_id, kind | Flow by physical posting kind and attributed issue segment |
| /inventory/reorder | outlet_id, ingredient_id, as_of, optional review_days from 0 to 1100 | Advice and evidence including assumption origin and unavailable components |
| /inventory/stockouts | Window, grain, outlet_id, dish_id | Rejected request counts and requested portions by reason |
| /purchases | Window, grain, outlet_id, supplier_id, ingredient_id | Procurement and delivery evidence |
| /events | Service window, grain, outlet_id, status, event_type, as_of | EventReport with service cohorts, totals and booking visibility through as_of. Credits follow the committed revision |
| /events/{id}/result | No additional filters | One EventDetail with separate quote, incurred charges and delivered result |
| /events/{id}/plan | Required as_of between booking and service, excluding service except open same-day plans | Plan with recipe references, missing dishes and conservative shortages |
| /waste/analysis | Window, grain, outlet_id, stage, reason, ingredient_id for raw or dish_id for prepared, optional as_of for cohort dispositions only | Waste with incident cost, quantities, separate stage rates and evidence for comparable periods |

Version 0.8.0 OpenAPI exposes the concrete Pydantic types. Request ID, context, actual dates, filters, coverage, warnings and bounded items accompany operational lists. Use decimal strings. No silent truncation above 5,000 grouped items or rates. Narrow the dates or filter a material on 413. Keep the existing signed-cursor records routes for detailed journals and master lists. A1 and A2 reject these operations with 422. Unknown or out-of-scope entities give 404, stale or missing promotion 409 and invalid combinations or incomplete windows 422. Authorization and database errors retain the shared sanitized envelopes.

## Simulation commands

Use B-work only with [explicit access](SECURITY_AND_PRIVACY.md#simulation-operator). Send JSON up to 32 KiB with a single Idempotency-Key of 16–96 ASCII letters, digits, underscores or hyphens. Every body requires expected_revision and business_date. Use integers or decimal strings and no unknown fields or query parameters. The result is a Confirmation with request_id, scoped dataset, simulation origin, currency, command_id, revision, replayed and affected record IDs. Reference writes return 403 after authorization. Revision, key reuse, duplicate data and capacity conflicts give 409. Unsupported inputs give 422. Do not retry with a fresh key after an uncertain response.

| Method and path | Additional request fields |
|---|---|
| POST /ingredients and /suppliers | Ingredient name and unit_id, or supplier code |
| POST /recipes | dish_id, yield_portions and parts containing ingredient_id, unit_id and input_qty |
| POST /stock-policies | outlet_id, ingredient_id, supplier_id, lead_days, safety_qty, pack_qty, review_days |
| POST /purchases | policy_id, ordered_qty, agreed_cost, due_on |
| POST /receipts | purchase_line_id, qty, unit_cost, expiry_date |
| POST /adjustments | lot_id, positive qty and shrinkage reason |
| POST /preparations | outlet_id, recipe_id, prepared_portions and optional event_id. Posts actual lot issues atomically |
| POST /waste | stage, qty, reason and either raw lot_id or prepared batch_id |
| POST /expenses | outlet_id, kind, amount and event_id for transport or other_direct |
| POST /events | outlet_id, event_type, service_date, expected_guests, optional quote and menu of dish_id and planned_portions |
| PATCH /events/{id} | action confirm, cancel or amend. Changes accept portions for one menu dish and/or expected_guests |
| POST /orders | outlet_id, ticket_key, discount, optional event_id and lines of dish_id, qty, unit_price and tax_amount |
| POST /servings | order_id, allocations of line_id, batch_id and served_portions plus actual_guests at first event delivery |
| POST /orders/{id}/refunds | line_id, credit_key and positive amount |

The [simulation sequence](OPERATIONS.md#simulation-commands) supersedes the earlier proposed write paths. No general table update, deletion, automatic purchase, unrestricted adjustment or anonymous write is exposed.

## Forecast reads

All six GETs are relative to /api/v1/datasets/{dataset_id}. Require the existing operator bearer and a permitted, committed dataset. Include optional revision to pin reads. Each response has request_id and context with scope, revision, provenance, coverage and currency. No training endpoint.

| Path | Additional query | Result |
|---|---|---|
| /forecasts/capabilities | None | Potential targets, horizon ceilings and restrictions. Eligibility still depends on the selected series |
| /forecasts/history | Series and optional start inclusive, end exclusive | Dated points, unit, profile and eligibility. Bounds stay inside coverage and weeks must fit wholly within them |
| /model-runs | limit 1-100 default 30, optional before positive ID exclusive | Newest first including failures, superseded and stale records |
| /model-runs/{id} | None | Scoped historical evidence, stored horizon, refit ID, generated time, dated estimates and status. A stale record remains available here |
| /forecasts | Series and optional steps within the horizon | Latest current forecast, or empty predictions and reason. Includes the stored horizon even when returning a shorter prefix |
| /forecasts/ingredients | outlet_id and optional planning=true | Daily ordinary simulation estimates with contributing model IDs, ingredient units and missing dishes. Planning adds lead demand, safety, position, due, reservations, pack and historical threshold |

Series requires positive outlet_id. target defaults to demand, grain to day. Alternatives are revenue and week. dish_id is optional and segment accepts restaurant or catering for simulated demand only. Revenue requires an entire simulated outlet. Daily forecasts have seven steps and weekly four. The origin is the final complete calendar label, distinct from the evaluation origins in evidence. The version is a run fingerprint. Forecast values are decimal strings rounded half even. Scores use floating-point values before output rounding. Uncertainty is INSUFFICIENT_CALIBRATION. No realized money or stock is implied.

The protected history and results identify unavailable series through INSUFFICIENT_HISTORY, INCOMPLETE_EVALUATION_BLOCK or NO_COMPLETED_RUN. Sparse history can be BASELINES_ONLY. Existing sanitized HTTP errors apply. Missing credentials give 401, forbidden origin 403, absent or inaccessible scope or series 404, revision mismatch or stale current read 409, unsupported targets, incomplete planning inputs or invalid parameters 422. Current failures can be inspected through the registry. No silent cross-release substitution. See [forecast policy](FORECASTING.md).

## Customer intelligence

Implemented operator GET paths under /api/v1/datasets/{dataset_id}/customers include summary, rfm, segments, segments/history and segments/history/{run_id}. Use [query parameters, reasons and response semantics](CUSTOMER_INTELLIGENCE.md#api-and-storage). No fitting or assignment download over HTTP.

## Phase 10 authentication, workspace & operational write routes

- `POST /api/v1/auth/login`, `GET /api/v1/auth/session`, `POST /api/v1/auth/logout`: Username/email + password login (`scrypt`), `HttpOnly` cookie sessions (`chinar_session`), per-session CSRF token (`X-CSRF-Token` required on cookie-authenticated mutations), and IP rate limit + account lockout.
- `GET /api/v1/workspace`: Returns active client workspace (`B-chinar-513d6eeeaacf52` when provisioned, or `B-work` in isolated disposable tests), separated research benchmark metadata (`A1`, `A2`, `B-full`), and authenticated user permissions (`read`, `write`, `import`, `export`).
- `GET /api/v1/datasets/{dataset_id}/activity`: Latest `audit_entry` / `command` operational feed.
- `GET /api/v1/datasets/{dataset_id}/export/workbook`: Streams a live `.xlsx` snapshot (`Reconciliation_Summary`, `Menu_Items`, `Sales_Orders`, `Catering_Events`, `Operating_Expenses`, `Waste_Records`, `README_Provenance`) with OWASP formula-injection neutralization.
- `POST /api/v1/datasets/{dataset_id}/imports/expenses`: Validates and atomically imports CSV or strict value-only XLSX operating expense batches into `B-chinar` or `B-work`.
- Operational write extensions on `B-chinar` & `B-work`: `POST /orders/record` (multi-line POS order with atomic FIFO batch issue & tax/discount calculation), `POST /customers`, `POST /dishes`, and `PATCH /dishes/{id}` (`B-chinar` only, audited).

## Phase 11 business reporting, analytical CSV & Power BI snapshot routes

All reporting and export routes under `/api/v1/datasets/{dataset_id}` enforce `authorize`, `permitted(request, dataset_id)`, explicit `export` permission (`has_permission(role, "export")`), and `REPEATABLE READ` PostgreSQL isolation. Supported `type` values: `executive`, `sales_profitability`, `inventory_procurement`, `catering`, `waste`, `customers`, `forecasting`.

- `GET /reports/preview`: Returns typed `ReportPreview` payload (`kpis`, `chart`, `secondary_chart`, `tables`, `warnings`, `disclosure`) assembled from authoritative backend services (`K01`–`K34`, INR, Asia/Kolkata).
- `GET /reports/business`: Generates and streams a branded multi-page A4 `application/pdf` management report (`Page X of Y`, logo, KPI grid, vector charts, wrapped tables, timestamp, dataset revision, concise simulated-data disclosure, Unicode `₹` TTF with clean ASCII fallback).
- `GET /exports/{export_table}`: Streams full filtered (unpaginated) `text/csv; charset=utf-8` rows from one of 11 allowlisted non-private `v_bi_*` views (`sales_orders`, `sales_lines`, `inventory_lots`, `inventory_movements`, `catering_events`, `waste`, `expenses`, `shrinkage`, `forecasts`, `customer_segments`, `reconciliation_summary`) with OWASP formula-injection neutralization. Private customer pseudonym/RFM views are rejected (`422`).
- `GET /reports/snapshot`: Downloads a scoped `Chinar_PowerBI_Snapshot_rev{N}.zip` package containing all 17 star-schema CSVs, `powerbi/Chinar_Theme.json`, `Chinar_Measures.dax`, `Chinar_DataModel.tmdl`, `chinar_snapshot_package.pq`, and `manifest.json` with SHA-256 checksums and reconciliation summary.

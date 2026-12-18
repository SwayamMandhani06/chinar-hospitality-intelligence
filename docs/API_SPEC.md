# FastAPI contract

Phase 01 provides two unscoped, read-only routes under `/api/v1`. No business endpoints exist. The catalogue and the dataset-scoped routes below remain planned. Never accept a second dataset ID in a request. Authenticate and authorize before looking up scoped objects.

## Service checks

| GET route | Success | Failure |
|---|---|---|
| `/api/v1/health` | 200 with `{"status":"ok"}` if FastAPI responds. No database call. | A transport failure means process health is unknown to the caller. |
| `/api/v1/ready` | 200 with `{"status":"ready"}` only after a fresh SQLAlchemy connection checkout and `SELECT 1` returning one. | 503 with code `DATABASE_UNAVAILABLE` for SQLAlchemy connectivity errors or failed probe. |

Both return `Cache-Control: no-store` and a generated `X-Request-ID`. Application errors carry code, safe message and request_id. Unexpected exceptions return a generic 500. CORS preflight rejection is handled separately by middleware. Swagger and OpenAPI are enabled only in development. Neither check reads business records or represents dataset availability. The local server uses http://127.0.0.1:8001 and the development OpenAPI title is Chinar Intelligence. See [live verification](PHASE_STATUS.md).

## Planned dataset semantics

- A read response carries dataset ID, kind, origin label, release, revision, source attribution, coverage, effective filters, as-of cutoff, timezone basis, metric version and request ID. Use ISO dates and offset-aware timestamps. For period queries require from and exclusive to. Allow only enumerated grains, sort fields, outlet, segment and resource filters defined by the [KPI contract](KPI_DEFINITIONS.md).
- Return each measure with ID, value, unit, currency where relevant, status, reason and evidence count. Amounts and ratios are decimal strings. Status is observed, simulated, forecast, estimated or unavailable, with source kind preserved independently. Unavailable values are null with a reason such as MISSING_COST, UNKNOWN_CURRENCY, INCOMPLETE_PERIOD, ZERO_DENOMINATOR, NO_IDENTITY or INSUFFICIENT_HISTORY. Unsupported filters fail visibly.
- Bind pagination cursors to scope, sort key, filters and revision. Default 50, maximum 200 proposed. Paginate detail independently from full-scope totals. A dashboard uses one overview snapshot or requests additional panels at its revision. Return conflict when the revision changes and refetch the entire selection. Do not silently mix revisions.
- Mutations require operator role, a scoped Idempotency-Key and expected revision. Same key and payload returns the original result, a changed payload conflicts. Public datasets allow approved source imports only, with no synthetic edits. Require an audit reason for corrections. No hard-delete endpoint.

## Resources

| Method and route | Request and response intent | Delivery |
|---|---|---|
| GET `/datasets` at version root | Permitted release names, kinds, dates, attribution and capabilities | 05 |
| POST `/imports/preview` | Multipart CSV or XLSX file group, mapping ID and manifest. Return attempt ID, validation state, digest, token if ready, bounded redacted sample, duplicates, counts and expiry. Large local batches can call the same service through CLI. | 04 service, 05 HTTP |
| GET `/imports`, `/imports/{id}` and `/imports/{id}/issues` | History with actor, status, counts, revision and safe row, sheet, field, code and resolution details | 05 |
| POST `/imports/{id}/commit` | Valid preview token and manifest hash. Return committed revision, insertion and no-op counts, or original receipt on replay. | 05 |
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

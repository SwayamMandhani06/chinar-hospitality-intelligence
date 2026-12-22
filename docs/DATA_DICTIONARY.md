# Canonical data dictionary

Design vocabulary for [schema](DATABASE_SCHEMA.md) and [measures](KPI_DEFINITIONS.md). These are target fields, never promises about source columns. Each group lists core required fields for a usable record. A question mark means optional at capture and mandatory for any dependent result. Preserve raw text, source units and source values in controlled lineage. An absent mandatory field rejects the record. An absent optional field disables affected capabilities.

## Shared types

- id and foreign keys are scoped identifiers. Store external codes as text including leading zeros. Dates are ISO calendar dates. Use timezone-aware instants when offsets are known, retain local dates and raw times otherwise. Never invent an offset. Record effective date separately from available_at and recorded_at. Historical reconstruction uses the information actually knowable at the origin.
- Money uses decimal in documented source currency, proposed NUMERIC(20,6) with higher-precision intermediate arithmetic. Quantity and conversion factors use decimal with sufficient precision for the input, initially NUMERIC(24,9). Reject excessive precision instead of silent truncation. Round final money to documented minor units, half up. Allocate residual minor units by largest remainder with stable ID tie-break. Percentages round only for display.
- Count fields are nonnegative integers unless the source proves fractional servings, which require separate quantity semantics. Boolean unknown differs from false. Missing, malformed, closed, empty and zero have distinct meanings. A recorded zero or an evidenced complete empty contribution can support zero.
- All business joins, revisions, keys and audits inherit dataset_id. Each timestamped correction carries reason, previous_id and author. Normalize units only with explicit conversion evidence. Never convert count to mass by assumption.

## Field groups

| Entity | Fields | Meaning and validation |
|---|---|---|
| dataset / dataset_access | namespace, kind, release, origin_label, source_uri, licence?, attribution?, manifest_hash, currency?, timezone?, revision, principal_id, role | Public releases require licence and attribution. Simulated releases require seed, generator version and configuration digest. Revision increases only on changed commits. |
| import_batch / source_file | manifest_hash, mapping_version, base_revision, actor, status, started_at, finished_at?, committed_revision?, file_name, sha256, size_bytes, format | Lifecycle previewing, invalid, ready, committing, committed, failed, replayed or expired. Hash ordered inputs and mappings. |
| source_row / issue / fact_source | file_id, sheet?, row_number, row_hash, business_key?, field?, error_code, severity, entity_kind, fact_id, source_row_id | Coordinates are 1-based. Retain a controlled link for each contributing source row. No raw sensitive value in errors. |
| command / audit_entry / coverage | request_key, payload_hash, actor, action, outcome, at, revision, outlet_id, segment?, business_date, family, state, evidence | Coverage per scope and input family, including refunds and expenses. Explicit all-segment scope differs from unknown. |
| outlet / category / dish / customer | code, name for non-person entities, timezone? on outlet, category_id? and serving_unit on dish, pseudonym on customer | Stable scoped codes. Customer display uses pseudonym only. No inferred identity from tender details. |
| sales_order | outlet_id, ticket_key, business_date, ordered_on?, served_at?, segment?, status, customer_id?, event_id?, currency?, completed_at? | Segment restaurant or catering when proven. State open, completed or cancelled. Business date is service date for fulfilled orders. Require ordered_on for cancellation cohorts. |
| order_line | order_id, line_key, dish_id, qty, unit_price?, gross_amount?, discount_amount?, tax_amount?, actual_food_cost?, cost_basis? | Fulfilled quantity positive. Prices and gross exclude pass-through taxes and tips. Gross may be derived from verified price and quantity. Discounts include allocated order concessions. |
| refund | line_id, credit_key, posted_at, amount, returned_qty?, status | Positive tax-exclusive amount. Posted credits alone reduce sales. Do not infer returned stock or unserved food. |
| daily_demand / weather_observation | outlet_id, dish_id, business_date, servings, station_code, observed_at, available_at?, variable, unit, value | Daily product counts and separate measured weather variables. Require one value per station, instant and variable. Do not treat observed weather as a forecast. |
| event / event_menu | outlet_id, event_key, booking_date, service_date, event_type, status, expected_guests, actual_guests?, quote?, dish_id, planned_portions | Booked, confirmed, delivered or cancelled. Planned portions per dish exclude duplicate obligations. Actual attendance required for per-guest results. |
| ingredient / unit_conversion | code, name, material_kind, base_unit, from_unit, to_unit, factor, valid_from, valid_to?, evidence | Food or nonfood. Positive factor converts source quantity to base quantity. Examples of separate dimensions are g, mL and each. |
| recipe / recipe_part | dish_id, valid_from, valid_to?, yield_portions, ingredient_id, input_qty, input_unit | Positive input per stated usable batch yield, including normal yield losses. Validity starts inclusive and ends exclusive. |
| supplier / purchase / purchase_line | supplier_id, supplier_code, outlet_id, document_key, ordered_on, due_on?, status, line_no, ingredient_id, ordered_qty, unit, agreed_cost?, currency? | Ordered, partially received, received or cancelled. Derive outstanding quantity from accepted lots and documented cancellations. |
| stock_lot / movement | ingredient_id, outlet_id, purchase_line_id?, received_at, expiry_date?, unit_cost?, currency?, lot_id, effective_at, kind, signed_qty, reason?, batch_id?, event_id?, segment? | Per-base-unit actual landed food cost. Opening, receipt and positive adjustment increase stock. Issue, raw waste and negative adjustment reduce it. Reversals reference originals. |
| stock_policy / reservation | outlet_id, ingredient_id, valid_from, lead_days, safety_qty, review_days, pack_qty, event_id, reserved_qty, status | Lead and review in calendar days, quantities in base units. Only unreleased, unconsumed reservations are active. |
| prep_batch / serving | outlet_id, recipe_id, completed_at, prepared_portions, closed_at?, event_id?, segment?, batch_id, line_id, allocation_key, served_portions, served_at | Positive actual yield and allocations. A serving links compatible outlet, dish and batch. Issue values determine batch food cost. Closed batches require reconciled disposition. |
| waste | incident_key, occurred_at, stage, movement_id?, batch_id?, qty, unit, reason, event_id?, segment? | Raw uses the magnitude of one linked stock loss. Prepared uses portions discarded. Enforce exclusive source, documented reason and positive quantity. |
| expense / cost_allocation | expense_key, incurred_on, outlet_id, class, amount, currency, event_id?, segment?, allocation_amount, basis | Accrual date and positive charge, reversals signed separately. One attribution basis, recorded once. |
| admin_user / auth_session | id, username, email, display_name, role, password_hash, is_active, failed_attempts, locked_until, csrf_token, expires_at, revoked_at | Authentication and RBAC directory (`administrator`, `manager`, `analyst`, `reviewer`) with scrypt hashes and server-side session cookies. |
| model_run | task, target, scope_hash, input_revision, input_hash, code_version, dependency_hash, seed, params, features, train_start, train_end, origin, trained_at, evaluation_window?, artifact_hash?, status | Preserve model and baseline names, feature availability rules and input vintages. Distinguish training clock from origin date. |
| fold_score / prediction | run_id, series_key, fold, split_dates, horizon, n, sum_abs_error, sum_squared_error, sum_abs_actual, target_date, grain, predicted_value, unit | Scores store aggregates for exact recomputation. Each forecast is labelled, dated and linked to one run. |
| customer_snapshot / segment_assignment | customer_id, window_start, as_of, recency_days, frequency, monetary, currency, run_id, cluster_id, diagnostics | Identity linked only within the selected dataset. Preserve fitted transformations and cluster stability evidence. |
| report_snapshot | filter_hash, revision, kpi_version, generated_at, source_manifest, checksum, location | Exact scope, source label, coverage, result types and attribution travel with a report. |

## Phase 02 source-to-target map

See the exact ordered headers and per-field diagnostics for [A1](../data/evidence/A1.profile.json) and [A2](../data/evidence/A2.profile.json). These are inspection decisions only. Keep codes as strings. No public input is eligible for an automatic financial import.

| CSV grain | Candidate representation | Withheld or conditional |
|---|---|---|
| A1 Receipt | Receipt_ID is unique. Store_Num identifies 10 stores. Date parses as month/day/two-digit year. Start_Time and End_Time are local hour:minute with unknown offset. Check_Num is a reused code. | Return and Drive_Thru are binary flags. Sub_Total, Tax, Discount_Amt and Total are decimal source amounts. Discount_Type is a label. Require semantics for status, return links, concessions, service time and currency. Exclude Server_Name, Cashier_Name, Server_Title and Cashier_Title. |
| A1 Item_on_receipt | Receipt_ID references header. Inv_Num is a partial menu reference. Preserve source positions including identical lines. Count is a positive integer. Price, Food_Cost, Sales_Total and Cost_Total parse as decimals. | No stable unique line key, proof of completeness, bundle rules, verified food-only cost basis or currency. No deduplication by value. |
| A1 Menu_item | Inv_Num is unique. Item_Description and Size describe SKUs. Cat_ID, Cat_Description, Sub_Cat_ID and Sub_Cat_Description are source classifications. | Size has 422 blanks. Separate coupons and miscellaneous items before assigning dishes. |
| A1 Ingredient and Ing_in_item | Ingredient_ID maps to Description. Ingredient_ID plus Inv_Num is unique in links. Quantity and Unit_Amt are integers. Unit is EACH or blank. | Packaging possible. Missing links, zero inputs and no confirmed yield or unit semantics prevent recipe projection. |
| A2 data_preprocessed | Semicolon-delimited. DEMAND_DATE parses as month.day.year. Each of CALAMARI, FISCH, GARNELEN, HAEHNCHEN, KOEFTE, LAMM and STEAK maps to daily servings at its observed date. | Unnamed first field is a candidate row index. Exclude the three totals from products and all supplied predictors from training until independently reconstructed. No fabricated receipts, prices or missing dates. |

## Simulation file contract

[Ordered fields, types and foreign keys](../scripts/hospitality/schema.py) are versioned with the generator. Every row begins with dataset_id and a table-local consecutive integer id. Resolve references only within that release. A question mark permits an empty cell, @ names a parent, zero allows a nonnegative integer, int denotes nonzero signed movement and unmarked numbers are positive. Dates use ISO calendar form. Minute timestamps use local Asia/Kolkata time. The scenario assumes immediate recording at occurrence. Booking, decision and actual service information become available separately.

- Outlet, unit, category, dish, ingredient, customer and supplier establish shared keys. Customer alias is synthetic. Policy identifies the outlet, material, supplier, pack, safety and lead time. Recipe refers to a dish. Part links recipe to material in its base unit.
- Orders carry time, optional customer and optional event. Catering channel determines the segment. Cancelled orders have no lines. Line holds the transaction price, gross, allocated discount and tax. Refund references that line. Header amount_due precedes refunds and includes tax.
- Event contains booking, decision, service, quote and attendance. Event_menu carries planned dish portions. Reservation records the planned material quantity and terminal status. Consumed closes the plan on delivery, releasing any difference. Only issues measure actual use. Expense links transport to events and keeps overhead separate.
- Purchase references policy. Lot records received quantities and cost, with no purchase for opening stock. Movement records signed base quantities and optional production batch. Adjustment explains shrinkage. Closing is a terminal control per policy.
- Batch records actual output and total issue cost. Serving allocates to line. Waste links one movement or one batch. Its exact milli-paise value is cost_numerator divided by cost_denominator. Coverage records one outlet-day. Rejected records one unfilled dish request and reason.

## Physical source mapping

The [physical column inventory](DATABASE_SCHEMA.md#column-inventory) supersedes conceptual field groups for Phase 03. It specifies types, optional fields and shared columns. The [migration SQL](../backend/alembic/versions/0001_hospitality.sql) defines exact PK, FK, uniqueness, status and check rules. The mappings below govern the [local adapters](ETL.md). Phase 04 refines the public candidates with the evidence-only mapping at the end.

### Ownership, coordinates and transformations

- Use manifest dataset_id verbatim for dataset and all its records. Map name, source_type, version, schema_version, license, currency, units, limitations and timezone directly when present. Map public source_url to source_ref and authors, publisher, DOI and supplied notices to attribution. For B use the immutable scenario ID for source_ref, config.seed for seed, generator_sha256 for generator_hash and the canonical configuration digest for config_hash. Map acquired_at or generated_at to source_at. Keep the manifest digest and external version independent of the committed revision counter. An unpopulated registry starts at revision zero. Assign the first verified business revision only on promotion.
- Each B CSV contributes dataset_id and id plus the columns below. Preserve id as text in source_key within that table. Resolve parent IDs by dataset and source key to internal id. Generate independent bigint IDs without assuming global uniqueness or using them as features. For records split across tables, keep the original source key and coordinate on each. Use stable namespaced business keys for later inputs. Resolve same-minute movement ties in original order.
- Each attempt carries a mapping version, actor, base revision and ordered manifest digest. Map file name, position, byte count, format and SHA-256 to source_file. Record file, sheet when applicable, 1-based position, row digest, normalized business key and outcome in source_row. Attach a redacted field and issue code to the coordinate for validation errors. Keep no raw row payload. Facts inherit revision, recording clock, optional availability and one originating coordinate or command.
- Below, identical names map directly. **P** means integer paise divided by 100. **M** means integer milli-paise divided by 100,000. Both produce major-unit decimals. Parent names map to their scoped internal IDs. Times use the B source timezone. Do not infer earlier availability from the final state.

| B CSV | Physical target and column mapping | Requirement support |
|---|---|---|
| outlet | outlet · name, timezone from release | A02 |
| unit | unit · symbol | C01, N05 |
| category | category · name | B02 |
| dish | dish · name, category → category_id, unit_price P, serving_unit portion | B02, G05 |
| ingredient | ingredient · name, unit → unit_id, material_kind food for the simulated recipe materials | C01 |
| supplier | supplier · code | C01 |
| customer | customer · alias → pseudonym | F01 |
| recipe | recipe · dish → dish_id, valid_from, yield_qty → yield_portions, open end | C04 |
| part | recipe_part · recipe, ingredient, unit → corresponding IDs, qty → input_qty | C04 |
| policy | stock_policy · outlet, ingredient, supplier → IDs, pack → pack_qty, safety → safety_qty, lead_days, valid_from from scenario start. review_days unavailable | C05 |
| event | event · outlet and customer → IDs, booked → booking_date, decided → decision_date, service → service_date, kind → event_type, expected and actual → guest counts, status, quote P | D01–D03 |
| event_menu | event_menu · event and dish → IDs, portions → planned_portions | D04 |
| reservation | reservation · event and ingredient → IDs, qty → reserved_qty, status | D04 |
| coverage | coverage · outlet → outlet_id, day → business_date, state, promotion as whole percent, family service and segment all. Cite scenario evidence. Separate evidence required for other families | N02, B04 |
| orders | sales_order · id → ticket_key, outlet, customer and event → IDs. at → local_time, business_date and ordered_on, served_at only if fulfilled. channel → channel and restaurant or catering segment, status, billed_state from delivered event on completion. gross, discount, tax, amount_due P | B01, B03, B05, G01–G02 |
| line | order_line · id → line_key, orders → order_id, dish → dish_id, outlet from ticket, qty, price → unit_price P, gross, discount and tax → corresponding amount columns P, cost_basis batch | B02, G01, G03 |
| refund | refund · id → credit_key, line → line_id, posted → posted_at, amount P, status. No physical return inferred | B05 |
| purchase | purchase · ordered → ordered_on, due → due_on, outlet and supplier via policy, state received only with matching lot. purchase_line · parent ID, line_no 1 for B, policy → policy_id with matching outlet, supplier and ingredient, qty → ordered_qty, cost → agreed_cost M | C02 |
| lot | stock_lot · policy → policy_id and matching context, purchase → purchase_line_id via document and B line 1, null for opening. received → received_at and received_on, expiry → expiry_date, qty, cost → unit_cost M | C02, C06–C07 |
| closing | closing_control · policy → policy_id, qty, as_of from final covered date. Reconcile only | C03, C06 |
| movement | movement · lot → lot_id and matching outlet and ingredient, at → effective_at, kind, signed → signed_qty, batch → batch_id. Unit via ingredient and cost via lot | C03, C06 |
| adjustment | adjustment · movement → movement_id, movement_kind from linked posting, reason | C03, G04 |
| batch | prep_batch · recipe, outlet and event → IDs, dish via recipe, at → completed_at, prepared → prepared_portions, cost → food_cost M. Establish closure by reconciliation | E01, G03 |
| serving | serving · batch and line → IDs with matching dish and outlet, qty → served_portions, served_at from B simultaneous production and service | E01 |
| waste | waste · at → occurred_at, movement and batch → exclusive IDs, movement_kind raw only for linked postings, qty, unit, reason, cost_numerator and cost_denominator unchanged as a milli-paise fraction | E02–E03 |
| expense | expense · outlet and event → IDs, day → incurred_on, kind, amount P. Transport links to the event | D02, G04 |
| rejected | rejected · outlet and dish → IDs, at → requested_at, qty, reason. No sale or stock posting | H01, H02 |

### Public columns and availability

Use [A1 headers](../data/evidence/A1.profile.json) and [A2 headers](../data/evidence/A2.profile.json) as the exact source inventories. The following Phase 03 candidates explain the evidence required for future promotion. Use the [implemented mapping](#implemented-public-evidence-mapping) for Phase 04. Unresolved mandatory information blocks promotion to sales.

| Public CSV | Target and withheld fields |
|---|---|
| Receipt | Store_Num → outlet.source_key, Receipt_ID → sales_order.ticket_key and scoped source_key, Date → candidate business_date subject to service evidence. Keep Start_Time and End_Time as source-local evidence until the service clock is known. Check_Num alone is unsafe. Hold Return, Drive_Thru and Discount_Type for classification. Hold Sub_Total, Discount_Amt, Tax and Total for reconciliation without asserting canonical gross, status, tax, currency or credits. Exclude Server_Name, Server_Title, Cashier_Name and Cashier_Title at first use. |
| Item_on_receipt | Receipt_ID → candidate order_id, Inv_Num → dish_id only on verified match. Preserve every file position. Count → candidate qty. Price and Sales_Total require price, concession and gross evidence. Withhold Food_Cost and Cost_Total from actual_food_cost. Quarantine negative, conflicting, ambiguous and unmatched records. No deduplication by value. |
| Menu_item | Inv_Num → dish.source_key, Item_Description → name, Cat_ID and Cat_Description → category key and name only after classification. Size, Sub_Cat_ID and Sub_Cat_Description stay source evidence. Withhold coupons, bundles and ambiguous units. |
| Ingredient | Ingredient_ID → ingredient.source_key, Description → name only when food classification and base unit are proven. No packaging assumptions. |
| Ing_in_item | Inv_Num and Ingredient_ID are candidate dish and material lookups. Hold Quantity, Unit and Unit_Amt until yield, units, direction and positive quantities are verified. Do not fabricate recipes. |
| data_preprocessed | DEMAND_DATE → daily_demand.business_date. Each of CALAMARI, FISCH, GARNELEN, HAEHNCHEN, KOEFTE, LAMM and STEAK identifies a product by its header, and its value → servings. Use the documented single-site release context, one distinct source key per date and product, with shared input coordinate. TOTAL, TOTAL_FISCHPROD and TOTAL_FLEISCH are checks only. Ignore the unnamed index and all remaining 281 predictor columns. Preserve missing dates as gaps. |

Zero is a measured value. A null customer denotes anonymous activity. A null monetary or time field is unavailable until supported by evidence. Coverage and registry limitations distinguish unknown from inapplicable. A missing observation has no row. Rejected or quarantined records retain coordinates and reasons without contributing canonical facts. Public currency, timezone, fabricated customers, placeholder dishes and imputed sales have no defaults.

## Implemented public evidence mapping

This supersedes provisional A1 sales targets. All public fields are identified by header. All imported observations have one source coordinate. An outlet or product derived from repeated evidence points to its first qualifying coordinate. Origin, contributor credits, publisher and license remain on the release.

| Source | Stored representation | Limit |
|---|---|---|
| Receipt | Store_Num as outlet key and label. Receipt_ID as receipt_observation.source_key. Date to observed_on. Start_Time and End_Time to started and ended. Return and Drive_Thru to raw flags. Sub_Total, Discount_Amt, Tax, Total to nominal decimal controls. item_rows counts linked occurrences before quarantine. | Check_Num repeats, Discount_Type lacks classification and staff fields are private. No status or currency assumptions. |
| Item_on_receipt | Receipt_ID resolves the parent. Inv_Num to menu_code on an exact menu match. Count, Price and Sales_Total to source_count, source_price and source_total. Source key is record position within the immutable file. | Cost fields lack historical basis. Invalid extension or negative price blocks the observation. Every occurrence retains its coordinate. |
| Menu_item, Ingredient, Ing_in_item | Inv_Num and Ingredient_ID support lookups. Validate Quantity and Unit for diagnostic flags. Keep row identity and issue only. | Descriptions, classifications, size, Unit_Amt and other attributes cannot prove a dish, food material or effective recipe. |
| A2 | Calendar date and seven named servings columns as above. The source's single outlet and the seven product headers become reference rows. | No observed weather, total, calendar encoding or lag is a forecast input here. |

B source keys are per-table decimal strings. Validated contiguous B IDs give deterministic dataset-local bigint IDs. The same number in another table or dataset carries no shared identity. Null source references stay null. Each B purchase maps to a document and line with the same origin. Reconciled simultaneous production and final disposition establish closed_at. No earlier availability is assumed.

## Simulation workspace

B-work has its own scope and identity. Initial source_key, source_row_id and source coordinates refer to the validated B-small seed at revision 1. Source closing controls apply only to that seed. Later facts have command_id and a scoped op/command/row source key. Command-owned updates preserve the origin and carry the latest revision. audit_entry.action contains sanitized JSON with operation, business_date, request_id and affected IDs. Actual posting time and audit time are separate. See [operating rules](OPERATIONS.md#simulation-commands).

## Forecast evidence

| Relation or response | Meaning |
|---|---|
| history point | Business date or week-ending Sunday, nonnegative decimal or missing, state and nullable stockout flag |
| model_run | Scoped evaluation ID, operator and timestamp, revision, series, target, unit, grain, outlet, optional dish and segment, last refit date, input hash, configuration fingerprint, winner or sanitized failure |
| evidence | Source digest, runtime, feature specification, seed, observed counts, validation and test origins, dated actual and predicted aggregates, fold and lead scores, sample sizes, timing and refit metadata |
| forecast_run | Linked evaluation and revision, independent refit identifier, creation time, step count and dated point estimates. Six decimal places for expected units, two for INR |
| status | Latest successful series at the current revision is current. Older successes are superseded within a revision or stale across revisions. A failed attempt has no usable forecast |
| material day | Forecast date, missing dish IDs and derived ingredient quantities in compatible base units. Incomplete totals are withheld |

## Customer intelligence

segment_run holds exclusive cutoff, start_date, revision, outcome, fingerprint and JSON evidence. segment_assignment links segment_run_id and customer_id to run-local cluster, days, orders and monetary in INR. Both keys include dataset_id. These replace the planned customer_snapshot representation. [Definitions](CUSTOMER_INTELLIGENCE.md).

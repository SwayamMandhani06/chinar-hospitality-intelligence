# Logical database design

Proposed PostgreSQL model for Phase 03. These are entity contracts, with no DDL or migrations. The [dictionary](DATA_DICTIONARY.md) defines fields, signs and optionality. Names are internal, independent of any source headers.

## Key and time conventions

The registry uses dataset_id as its primary key. Every scoped entity below carries dataset_id plus its own id as composite primary key. All references include dataset_id, including nullable relationships, provenance and run output. Enforce natural uniqueness within scope in addition to surrogate IDs. Source keys are preserved as text. Where a file lacks stable line identity require verified disambiguation or reject overlapping reimports. Use restricted deletes. Immutable facts retain source_row_id or command_id, recorded_at, effective business date and creation revision. Amendments link prior facts and preserve audit history.

```mermaid
erDiagram
    DATASET ||--o{ IMPORT_BATCH : receives
    IMPORT_BATCH ||--o{ SOURCE_ROW : validates
    OUTLET ||--o{ SALES_ORDER : serves
    CUSTOMER o|--o{ SALES_ORDER : places
    EVENT o|--o{ SALES_ORDER : billed
    SALES_ORDER ||--o{ ORDER_LINE : contains
    DISH ||--o{ ORDER_LINE : sold
    ORDER_LINE ||--o{ REFUND : credits
    DISH ||--o{ RECIPE : versions
    RECIPE ||--|{ RECIPE_PART : includes
    INGREDIENT ||--o{ RECIPE_PART : requires
```

```mermaid
erDiagram
    SUPPLIER ||--o{ PURCHASE : supplies
    PURCHASE ||--|{ PURCHASE_LINE : requests
    PURCHASE_LINE o|--o{ STOCK_LOT : receives
    INGREDIENT ||--o{ STOCK_LOT : identifies
    STOCK_LOT ||--|{ MOVEMENT : posts
    PREP_BATCH o|--o{ MOVEMENT : consumes
    PREP_BATCH ||--o{ SERVING : yields
    ORDER_LINE ||--o{ SERVING : fulfills
    PREP_BATCH o|--o{ WASTE : discards
    EVENT o|--o{ PREP_BATCH : commissions
```

## Entities, grain and constraints

| Entities | Grain and business keys | Integrity and use |
|---|---|---|
| dataset, dataset_access | One immutable source version or simulation scenario, one principal grant per scope | Kind public or simulated, unique namespace and release, current revision, explicit role. A1 and A2 are separate public namespaces. |
| import_batch, source_file, source_row, issue | Attempt, file in attempt, sheet and row in file, validation finding | File hashes, mapping digest, row digest, normalized key, outcome and lineage. Unique committed manifest per dataset. Many input rows may link to one fact through fact_source. |
| command, audit_entry, coverage | One scoped request key, one action log, one outlet/segment/day/measure-family assertion | Bind request to payload and response. Preserve failures separately. Distinguish complete, partial, closed and unknown periods. |
| outlet, category, dish, customer | One source location, classification, menu SKU and pseudonymous person | Scope-unique codes. Dish references category when known. Prevent coupon codes becoming dishes. Keep dated classifications if changes occur. |
| sales_order, order_line, refund | One verified outlet ticket, one sale line per ticket and source position, one posted credit allocation per line and credit key | Composite ticket key includes business date and terminal when needed. Completed orders require fulfilled lines. Cancelled orders may have no lines. A refund references its original line and cannot exceed remaining consideration. |
| daily_demand, weather_observation | One outlet, product and date observation, one station and observation time per weather variable | Independent benchmark facts without synthetic tickets. No mixing daily facts and rolled-up orders for one target. Weather joins need verified station and availability. |
| event, event_menu | One booking per outlet and external event key, one dish plan per event | State, guests and service date. Several orders can bill one delivered event. Catering orders require an event in simulation. A quote is never a sale. |
| ingredient, recipe, recipe_part, unit_conversion | One material, one dated dish yield version, one ingredient per version, one approved material conversion per unit pair and validity period | No overlapping active recipes for a dish. Positive yields, quantities and conversion factors. Keep packaging distinct. |
| supplier, purchase, purchase_line | One supplier, one purchase document, one ordered item per line number | Outlet and supplier on header. Track expected delivery, remaining quantities and actual receipts separately. |
| stock_lot, movement, stock_policy, reservation | One received or opening lot, one signed posting, one dated outlet/ingredient policy, one active event-ingredient allocation | Receipt references purchase line unless opening. Enforce unique posting per originating action and lot split. Lock and verify nonnegative stock. Do not reserve the same requirement twice. |
| prep_batch, serving, waste | One completed production run, one batch-to-line allocation, one loss per lot or batch and incident key | Raw waste references a unique negative movement. Prepared waste references a batch instead. Sum of served and discarded portions cannot exceed yield. Closing stock of prepared food must reconcile. |
| expense, cost_allocation | One incurred expense, one documented assignment of an expense to a scope | Classify direct event versus overhead. Sum allocations to source amount exactly. Preserve unallocated scope, forbid food purchases or ledger losses as duplicate expenses. |
| model_run, fold_score, prediction | One model fit or validation run, one fold/series/model/horizon, one run/series/target date/horizon | Track input and evaluation revision, training and forecast dates, failure state, baselines, sufficient statistics, artifact digest. |
| customer_snapshot, segment_assignment, report_snapshot | One customer per as-of window, one customer per segmentation run, one frozen export manifest per filter hash and revision | Store window and scope, features, cluster diagnostics, metric version, snapshot digest, source label and generation time. |

## Derived grains and checks

Use typed lineage links with scoped foreign keys for each supported fact type. Keep explicit order date separate from service date. A cancelled ticket may have zero lines, but the completed state requires at least one fulfilled line. On completion verify that any existing serving allocations plus newly posted ones match each prepared dish quantity exactly. Enforce unique source allocation keys, cap allocation at both batch and line capacity, and reject a second posting for the same fulfilment. Historical sources without production records may use the verified line-cost basis or leave cost unavailable.

- sales_line aggregates refund allocations before joining to fulfilled lines. order_totals collapses by ticket. daily_sales aggregates from the correct grain. A payment table is unnecessary unless tender reconciliation becomes a requirement. Never join split tenders into sales lines.
- lot_balance sums signed quantities through a cutoff. daily_stock_value includes inactive days with a proven opening. batch_cost totals issue values once. served_cost allocates from batches to lines. waste_cost values raw and prepared loss separately.
- event_result combines billed lines, served food, attributed losses and direct expenses after each has been grouped by event. customer_window uses qualified ticket totals. The same sale contributes once to consolidated results.
- For simple public sources use only supported entities. Documented actual line food costs may substitute for serving allocations, with an exclusive cost_basis per line. Incompatible definitions disable consolidated food cost.
- Suggested indexes include scoped outlet/date/status on orders, scoped order on lines, scoped line/posting time on refunds, scoped lot/time on movements, scoped customer/date on orders and scoped revision/status on runs. Validate with execution plans on measured volumes. Enforce cross-row sums inside the locked transaction and run independent reconciliation checks.

## Phase 02 evidence for logical refinement

The [field map](DATA_DICTIONARY.md) separates source evidence from eligible facts. Keep the A1 receipt code verbatim. Outlet, date and check number collide. The item file lacks a reliable line key. Keep file hash and row position for lineage and block overlapping changes until disambiguated. A2 uses the release's single-site context with date and product column. Never mint tickets for it.

For B only, the flat scenario files compress a single-line purchase into one header with policy identifying outlet, supplier and material. A linked stock lot records its single full receipt. Rejected requests and terminal balances are evidence of unfilled demand and closing reconciliation. Neither posts stock. One line per batch and one bill per delivered event are fixture constraints. Retain general allocation and multibill capability in the design. Consider a scoped rejection fact and a closing control record at schema review. No DDL, database migration or change to the KPI contract is enacted.

# PostgreSQL storage contract

Revision `0001_hospitality` starts at Alembic base and advances through `0006_workspace_auth` (45 mapped tables in [Models](../backend/app/models/__init__.py) plus `alembic_version`). [Frozen DDL](../backend/alembic/versions/0001_hospitality.sql) and [auth workspace migration](../backend/alembic/versions/0006_workspace_auth.sql) give exact PostgreSQL types, keys, nullability, named constraints, and index definitions. `0006_workspace_auth` adds `admin_user` and `auth_session` with `FORCE ROW LEVEL SECURITY` (`SELECT, INSERT, UPDATE` granted to `chinar_app`, nothing to `chinar_reader`), expands `immutable_seed`, `no_reference_commands`, `check_revision()`, and `workspace_edits` to support both `B-work-a8c70231b2443961` and `B-chinar-513d6eeeaacf52` plus audited `dish` updates in `B-chinar`, while keeping `A1`, `A2`, `B-small`, and `B-full` immutable. See [source mappings](DATA_DICTIONARY.md#physical-source-mapping), [migration instructions](TESTING.md#database-verification-on-windows) and [evidence](PHASE_03_REPORT.md).

## Ownership and lineage

The dataset primary key is the manifest's text dataset_id. A unique source type, reference and version identify a release. Use the simulation configuration identity as its reference so different scenarios cannot collide. Each other table has primary key (dataset_id, id) and a restricted foreign key to the registry. Every parent reference includes dataset_id, including credits, optional commands, provenance and reversals. Additional matching columns ensure compatible outlet, product, material, unit and posting type. Supporting UNIQUE constraints that extend a primary key are required as exact composite FK targets.

Each business row has a table-local source_key unique in its dataset, an internal bigint id and exactly one source_row_id or command_id. Several facts can trace to one input. Where several source rows contribute, retain separate typed parent facts and references. A new many-to-one mapping without a suitable parent requires a reviewed linkage migration. Do not discard competing origins. A manifest may have many failed attempts but only one committed receipt per release. Duplicate row contents can occupy distinct file positions. CSV rows with a null sheet still have unique coordinates.

## Entity relationships

Diagrams show stored relationships by domain. Common dataset, source and command links are explained above. A child count of zero is permitted by the keys. Completion and conservation checks apply separately.

```mermaid
erDiagram
    dataset ||--o{ dataset_access : grants
    dataset ||--o{ import_batch : receives
    import_batch ||--o{ source_file : lists
    source_file ||--o{ source_row : locates
    source_row ||--o{ issue : flags
    dataset ||--o{ command : scopes
    command o|--o{ audit_entry : records
    import_batch o|--o{ audit_entry : records
```

```mermaid
erDiagram
    outlet ||--o{ coverage : documents
    outlet ||--o{ daily_demand : observes
    dish ||--o{ daily_demand : measures
    category o|--o{ dish : groups
    outlet ||--o{ sales_order : serves
    customer o|--o{ sales_order : places
    event o|--o{ sales_order : bills
    sales_order ||--o{ order_line : contains
    dish ||--o{ order_line : identifies
    order_line ||--o{ refund : credits
    order_line ||--o{ serving : receives
    prep_batch ||--o{ serving : supplies
    outlet ||--o{ rejected : records
    dish ||--o{ rejected : requested
```

```mermaid
erDiagram
    customer o|--o{ event : books
    outlet ||--o{ event : hosts
    event ||--o{ event_menu : plans
    dish ||--o{ event_menu : lists
    event ||--o{ reservation : reserves
    ingredient ||--o{ reservation : needs
    event o|--o{ expense : incurs
    outlet ||--o{ expense : charges
    expense o|--o| expense : reverses
    event o|--o{ prep_batch : commissions
    outlet ||--o{ prep_batch : prepares
    dish ||--o{ recipe : versions
    recipe ||--o{ prep_batch : produces
    recipe ||--o{ recipe_part : requires
    ingredient ||--o{ recipe_part : measures
    unit ||--o{ ingredient : defines
```

```mermaid
erDiagram
    outlet ||--o{ stock_policy : manages
    ingredient ||--o{ stock_policy : governs
    supplier ||--o{ stock_policy : supplies
    stock_policy ||--o{ closing_control : reconciles
    outlet ||--o{ purchase : orders
    supplier ||--o{ purchase : fulfills
    purchase ||--o{ purchase_line : contains
    stock_policy ||--o{ purchase_line : specifies
    stock_policy ||--o{ stock_lot : identifies
    purchase_line o|--o{ stock_lot : receives
    stock_lot ||--o{ movement : posts
    movement o|--o| movement : reverses
    prep_batch o|--o{ movement : consumes
    movement ||--o| adjustment : explains
    movement o|--o| waste : loses
    prep_batch o|--o{ waste : discards
```

## Precision and dates

- Money and lot rates use NUMERIC(20,6) in the dataset's documented major currency. Base quantities use NUMERIC(24,9). Servings, counts, guests, exact fraction components and whole promotion percentages are bigint. Promotion is bounded from 0 through 100. Numeric checks exclude NaN. PostgreSQL can round surplus scale on assignment. Intake must reject excess precision before binding, use Decimal and preserve exact fractions through allocation. Unknown denomination disables money outputs. Mixed denominations require separate reviewed scopes.
- B ticket and expense amounts divide by 100, lot, purchase and batch costs by 100,000. The original waste fraction is milli-paise, with a positive denominator. Derive major units only after division at adequate precision. Use half-up final minor-unit rounding and stable largest-remainder allocation as defined in the [KPI contract](KPI_DEFINITIONS.md). Order amount_due includes tax before credits. Revenue excludes tax. Header controls, quotes and menu prices never replace transaction lines.
- Preserve service, ordering, decision, expiry, receipt, purchase and coverage dates as local DATE. Store proven instants as TIMESTAMPTZ and source timezone on the registry or outlet. Keep a local TIME without offset separately on tickets. B uses Asia/Kolkata, including the 23:30 credit time. A1 clocks have no established offset or overnight interpretation. A2 dates are calendar observations. Keep unavailable instants null or withhold the record where required. Do not derive a business date by truncating a UTC instant. available_at records knowability, recorded_at the database clock.

## Integrity boundaries

- The database checks statuses, signs, positive quantities, ordered intervals, nonnegative charges, arithmetic when known, recipe base unit and the exclusive basis for actual line cost. Multiple credits may reference one original line. Completed catering tickets must identify a delivered event matching outlet and service date. Multiple distinct bills are legal. Event expenses are direct or overhead by classification. Positive expense reversals reference a single original and subtract in K33.
- Opening and receipt movements are positive with one intake per lot. Issues and raw losses are negative. Adjustments and reversals are signed nonzero. Issues require a batch and occur once per batch and lot. A reversal must target the same lot. Lot to purchase line and batch to serving to line provide procurement and ticket lineage. A raw loss references one unique raw posting. Prepared waste has only a batch and whole portions. Closing controls and reservations never post stock.
- Later writers must lock the scoped dataset, check revision, serialize competing writes and reconcile before promotion. Enforce status transitions, recipe interval non-overlap, direct costs, credit timing and cumulative caps, line and batch capacities, event identity, receipt terms, reversal signs and magnitudes, disposition completeness and source availability. Reject incorrect lot units, duplicate logical actions, unbalanced loss values, missing adjustment explanations and use after expiry. Replay signed stock in (effective_at, id) order per lot, preserve same-time source sequence, prevent negative prefixes and reject unsafe backdating. No row CHECK pretends to verify other rows. No triggers.
- Source evidence does not justify transfers, independent balance tables, tender facts, separate discount tables, unit conversions, weather, cost allocation splits or model and reporting outputs yet. Add reviewed structures when their inputs and owning phases require them. Existing discount allocations, direct expense links, base units and reversal links support the current data without duplicate facts.

## Index strategy

Primary and natural keys start with the scope on business tables. The ticket key covers outlet and day. A separate day index handles all-outlet windows. Customer and event lookups exclude null links. Order and line keys support drill-down. Dish history, credit time, service dates, batch allocations, receipt links, waste time and issue coordinates have explicit indexes. File and row uniqueness cover batch traversal. Partial unique indexes guard committed manifests, active reservations, intake, split issues and reversals.

Movement history follows dataset, outlet, ingredient, time and id. The lot path uses dataset, lot, time and id. These support bounded chronological retrieval with stable ties. Measure write cost and size with real ingestion before adding or removing indexes. No partitioning, derived balance or materialized view. The [plan test](../backend/tests/test_storage.py) prints EXPLAIN ANALYZE with buffers on 5,004 synthetic postings. The Windows host run used ix_movement_history, returned 25 rows with 7 shared buffer hits, and measured 0.040 ms execution and 0.236 ms planning time. This bounded synthetic test does not establish full ledger performance. Full ledger evaluation belongs after authorized ingestion.

## Column inventory

The inventory below groups common fields once. A question mark denotes a nullable column. All other columns are required. Every table except dataset includes dataset_id TEXT and id BIGINT. Tables marked F additionally include source_key TEXT, source_row_id BIGINT?, command_id BIGINT?, revision BIGINT, recorded_at TIMESTAMPTZ and available_at TIMESTAMPTZ?. All tables use scoped keys as described above. See the DDL for exact composite targets and constraints.

| Table | Additional columns |
|---|---|
| `dataset` | `dataset_id` TEXT, `name` TEXT, `source_type` TEXT, `source_ref` TEXT, `version` TEXT, `schema_version` BIGINT, `license` TEXT, `attribution` TEXT?, `manifest_hash` TEXT, `seed` BIGINT?, `generator_hash` TEXT?, `config_hash` TEXT?, `currency` TEXT?, `units` TEXT, `timezone` TEXT?, `limitations` TEXT?, `revision` BIGINT, `status` TEXT, `source_at` TIMESTAMPTZ?, `registered_at` TIMESTAMPTZ |
| `command` | `actor` TEXT, `request_key` TEXT, `payload_hash` TEXT, `revision` BIGINT |
| `dataset_access` | `principal` TEXT, `permission` TEXT |
| `import_batch` | `manifest_hash` TEXT, `mapping_version` TEXT, `actor` TEXT, `base_revision` BIGINT, `committed_revision` BIGINT?, `started_at` TIMESTAMPTZ, `finished_at` TIMESTAMPTZ?, `status` TEXT |
| `audit_entry` | `command_id` BIGINT?, `import_batch_id` BIGINT?, `actor` TEXT, `action` TEXT, `outcome` TEXT, `revision` BIGINT, `recorded_at` TIMESTAMPTZ |
| `source_file` | `import_batch_id` BIGINT, `position` BIGINT, `file_name` TEXT, `sha256` TEXT, `size_bytes` BIGINT, `format` TEXT |
| `source_row` | `source_file_id` BIGINT, `sheet` TEXT?, `row_number` BIGINT, `row_hash` TEXT, `business_key` TEXT?, `outcome` TEXT |
| `category` F | `name` TEXT |
| `customer` F | `pseudonym` TEXT |
| `issue` | `source_row_id` BIGINT, `field` TEXT?, `error_code` TEXT, `severity` TEXT |
| `outlet` F | `name` TEXT, `timezone` TEXT? |
| `supplier` F | `code` TEXT |
| `unit` F | `symbol` TEXT |
| `coverage` F | `outlet_id` BIGINT, `business_date` DATE, `family` TEXT, `segment` TEXT, `state` TEXT, `evidence` TEXT, `promotion` BIGINT? |
| `dish` F | `name` TEXT, `category_id` BIGINT?, `serving_unit` TEXT, `unit_price` NUMERIC(20, 6)? |
| `event` F | `outlet_id` BIGINT, `customer_id` BIGINT?, `booking_date` DATE, `decision_date` DATE?, `service_date` DATE, `event_type` TEXT, `expected_guests` BIGINT, `actual_guests` BIGINT?, `status` TEXT, `quote` NUMERIC(20, 6)? |
| `ingredient` F | `name` TEXT, `unit_id` BIGINT, `material_kind` TEXT |
| `purchase` F | `outlet_id` BIGINT, `supplier_id` BIGINT, `ordered_on` DATE, `due_on` DATE?, `status` TEXT |
| `daily_demand` F | `outlet_id` BIGINT, `dish_id` BIGINT, `business_date` DATE, `servings` BIGINT |
| `event_menu` F | `event_id` BIGINT, `dish_id` BIGINT, `planned_portions` BIGINT |
| `expense` F | `outlet_id` BIGINT, `incurred_on` DATE, `event_id` BIGINT?, `kind` TEXT, `amount` NUMERIC(20, 6), `reversal_of` BIGINT? |
| `recipe` F | `dish_id` BIGINT, `valid_from` DATE, `valid_to` DATE?, `yield_portions` BIGINT |
| `rejected` F | `outlet_id` BIGINT, `dish_id` BIGINT, `requested_at` TIMESTAMPTZ, `qty` BIGINT, `reason` TEXT |
| `reservation` F | `event_id` BIGINT, `ingredient_id` BIGINT, `reserved_qty` NUMERIC(24, 9), `status` TEXT |
| `sales_order` F | `outlet_id` BIGINT, `customer_id` BIGINT?, `event_id` BIGINT?, `billed_state` TEXT?, `ticket_key` TEXT, `business_date` DATE, `ordered_on` DATE?, `local_time` TIME?, `served_at` TIMESTAMPTZ?, `segment` TEXT?, `channel` TEXT?, `status` TEXT, `gross` NUMERIC(20, 6)?, `discount` NUMERIC(20, 6)?, `tax` NUMERIC(20, 6)?, `amount_due` NUMERIC(20, 6)? |
| `stock_policy` F | `outlet_id` BIGINT, `ingredient_id` BIGINT, `supplier_id` BIGINT, `valid_from` DATE, `pack_qty` NUMERIC(24, 9), `safety_qty` NUMERIC(24, 9), `lead_days` BIGINT, `review_days` BIGINT? |
| `closing_control` F | `policy_id` BIGINT, `as_of` DATE, `qty` NUMERIC(24, 9) |
| `order_line` F | `order_id` BIGINT, `outlet_id` BIGINT, `line_key` TEXT, `dish_id` BIGINT, `qty` BIGINT, `unit_price` NUMERIC(20, 6)?, `gross_amount` NUMERIC(20, 6)?, `discount_amount` NUMERIC(20, 6)?, `tax_amount` NUMERIC(20, 6)?, `cost_basis` TEXT?, `actual_food_cost` NUMERIC(20, 6)? |
| `prep_batch` F | `recipe_id` BIGINT, `dish_id` BIGINT, `outlet_id` BIGINT, `event_id` BIGINT?, `completed_at` TIMESTAMPTZ, `closed_at` TIMESTAMPTZ?, `prepared_portions` BIGINT, `food_cost` NUMERIC(20, 6)? |
| `purchase_line` F | `purchase_id` BIGINT, `line_no` BIGINT, `policy_id` BIGINT, `outlet_id` BIGINT, `supplier_id` BIGINT, `ingredient_id` BIGINT, `ordered_qty` NUMERIC(24, 9), `agreed_cost` NUMERIC(20, 6)? |
| `recipe_part` F | `recipe_id` BIGINT, `ingredient_id` BIGINT, `unit_id` BIGINT, `input_qty` NUMERIC(24, 9) |
| `refund` F | `line_id` BIGINT, `credit_key` TEXT, `posted_at` TIMESTAMPTZ, `amount` NUMERIC(20, 6), `returned_qty` BIGINT?, `status` TEXT |
| `serving` F | `batch_id` BIGINT, `line_id` BIGINT, `outlet_id` BIGINT, `dish_id` BIGINT, `served_at` TIMESTAMPTZ, `served_portions` BIGINT |
| `stock_lot` F | `policy_id` BIGINT, `outlet_id` BIGINT, `ingredient_id` BIGINT, `supplier_id` BIGINT, `purchase_line_id` BIGINT?, `received_on` DATE, `received_at` TIMESTAMPTZ, `expiry_date` DATE?, `qty` NUMERIC(24, 9), `unit_cost` NUMERIC(20, 6)? |
| `movement` F | `outlet_id` BIGINT, `ingredient_id` BIGINT, `lot_id` BIGINT, `effective_at` TIMESTAMPTZ, `kind` TEXT, `signed_qty` NUMERIC(24, 9), `batch_id` BIGINT?, `reversal_of` BIGINT? |
| `adjustment` F | `movement_id` BIGINT, `movement_kind` TEXT, `reason` TEXT |
| `waste` F | `occurred_at` TIMESTAMPTZ, `movement_id` BIGINT?, `movement_kind` TEXT?, `batch_id` BIGINT?, `qty` NUMERIC(24, 9), `unit` TEXT, `reason` TEXT, `cost_numerator` BIGINT?, `cost_denominator` BIGINT? |

## Revision 0002_observations

[Migration](../backend/alembic/versions/0002_observations.py) and [frozen DDL](../backend/alembic/versions/0002_observations.sql) append two evidence tables. Revision 0001 is unchanged. A receipt has no verified fulfilment status. An observed SKU alone cannot establish a saleable dish or an order line. Requiring the operational keys would force invented values. Both new tables inherit F metadata above, restricted source links and forced release_scope policies. Runtime gets SELECT and INSERT only. The reporting login receives neither. No operational constraint, KPI definition or speculative index changed.

| Table | Required columns beyond F | Checks |
|---|---|---|
| receipt_observation | outlet_id bigint, observed_on date, started and ended time, return_flag and drive_thru boolean, subtotal, discount, tax and total numeric(20,6), item_rows bigint | Scoped outlet, nonnegative occurrence count and exact source extension after header concession and tax |
| item_observation | receipt_id bigint, menu_code text, source_count bigint, source_price and source_total numeric(20,6) | Scoped receipt observation, positive count, nonnegative price and exact extension |

The receipt occurrence count includes source items placed in quarantine. Money-like fields preserve source magnitudes only. Unknown denomination, return semantics, unproven status and partial coverage block financial use. See [full-scale measurements](PHASE_04_REPORT.md).

## Revision 0003_operations

The [forward migration](../backend/alembic/versions/0003_operations.py) retains all 39 relations. Restrictive insert policies on 31 fact tables allow seed rows at revision 1 only while the scoped dataset is at revision 0. Subsequent inserts require a command in the pinned B-work scope. Commands and their facts must carry the next dataset revision. The trigger permits only single-step advances and bars every other scope from advancing past initial promotion. Only command-owned B-work events, menu portions, reservations, order state, purchase state and batch closure have narrow update grants with restrictive policies. No delete grant. Existing command and audit tables hold hashed request keys, input digest, role, time, record IDs and revision. The owner applies the migration, with downgrade restricted to disposable tests. The Windows host applied 0003 and passed the disposable migration cycle and both schema comparisons.

## Revision 0004_forecasts

The [migration](../backend/alembic/versions/0004_forecasts.py) applies [frozen SQL](../backend/alembic/versions/0004_forecasts.sql) after 0003_operations, taking the mapped count from 39 to 41. Both tables use (dataset_id, id), forced RLS and scoped foreign keys. Restricted runtime grants allow SELECT and INSERT. Inserts require the active dataset revision and operator permission. No changes to original fact grants or revision triggers.

model_run has scoped outlet and optional dish links, a series/revision lookup index and one successful record per dataset and fingerprint. A failure has a reason instead of a model. forecast_run references a matching model ID and revision and enforces one 4- or 7-element array per model, with a distinct scoped refit ID. The service validates horizon, dates and values and writes both records in one transaction. Lifecycle status is derived at read time. Downgrade is restricted to disposable databases during online execution.

## Customer intelligence

Migration [0005_customers](../backend/alembic/versions/0005_customers.sql) brings the mapped total to 43. Two append-only tables use composite scoped keys, forced RLS and operator-only writes at the active revision. Assignment uniqueness is per release, run and customer. Run revision and customer references are enforced by foreign keys. No reader grants. [Storage semantics](CUSTOMER_INTELLIGENCE.md#api-and-storage).

## Revision 0006_workspace_auth & 0007_bi_reporting_views

- `0006_workspace_auth` adds `admin_user` and `auth_session` under forced RLS for administrator authentication (`scrypt`), CSRF protection, and account lockout (`45` persisted base tables).
- [0007_bi_reporting_views](../backend/alembic/versions/0007_bi_reporting_views.py) and [0007_bi_reporting_views.sql](../backend/alembic/versions/0007_bi_reporting_views.sql) define 19 `WITH (security_invoker = true)` star-schema views (6 dimensions, 12 facts, and `v_bi_reconciliation_summary`). Only the 17 non-private analytical views (and non-PII `model_run`, `forecast_run`, aggregate `segment_run`) grant `SELECT` to the read-only `chinar_reader` role; `v_bi_dim_customer`, `v_bi_fact_customer_rfm`, `customer`, and `segment_assignment` remain restricted to `chinar_app`.

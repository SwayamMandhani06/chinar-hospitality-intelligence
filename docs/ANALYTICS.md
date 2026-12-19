# Sales and profitability analytics

## Implementation matrix

The [KPI contract](KPI_DEFINITIONS.md) governs each row. Shared fields below are part of every row. Windows verification reconciled both B read services with independent source controls at revision 1. See the [results](PHASE_06_REPORT.md#performance-and-reproduction). Phase 07 retains operational writes, full lifecycle reconciliation and waste reporting.

- B means one committed, validated B-small or B-full revision in INR. S means local business_date in [start, end), optional outlet_id and segment. L adds dish_id and category_id. Use sales_order.id with status completed and at least one order_line. Exclude open and cancelled. Catering contributes through delivered bills only, never event quotes. Never subtract tax, stock purchases or payments.
- D is order_line.discount_amount, already proportional including any order discount. R is sum of refund.amount with status posted by line through the release snapshot, capped at gross less D. Pending and void are excluded. Restate the service date for later credits. Counts, quantities and food cost survive full refunds. No order-level refund or unallocated coupon exists in the B mapping.
- All formulas require complete evidence. Missing components propagate null and reason. Only a fully covered empty B scope supports additive zero. Every divisor must be positive. Ticket figures require whole orders. Product selections instead identify qualifying tickets. Shares use all selected groups before limiting, with distinct qualifying orders as the base for product order reach. Product reaches can overlap.
- Cost-independent sales use the immutable line price. Food-dependent rows require complete historical serving allocations. K10 additionally requires complete expense, disposal and shrinkage evidence. Cost dates are local occurrence dates. No segment or product apportionment of common charges.

| ID and meaning | Inputs and calculation | Grain and filters | Requirements |
|---|---|---|---|
| K01 gross before concessions | Sum order_line.gross_amount, fallback qty times unit_price | L, line | A01 G01 B01 |
| K02 net sales | K01 less D and R | L, line | G01 B05 |
| K03 billed revenue | K02 including linked catering lines once | L, line | A01 B01 B03 D02 G01 |
| K04 eligible orders | Count sales_order.id after grouping eligible lines by ticket | S | G02 A01 |
| K05 average ticket | K03 / K04 | S | G02 A01 |
| K06 growth | 100 times change in K03 / comparable prior K03 | L, two complete intervals | B04 A03 |
| K07 served food COGS | Sum serving.served_portions times prep_batch.food_cost / prepared_portions, or line.actual_food_cost under actual basis only | L, serving to line | G03 |
| K08 gross profit | K03 less K07 | L | G03 A01 |
| K09 gross margin | 100 times K08 / K03 | L | G03 |
| K10 operating result | K08 less K33, K13 and verified shrinkage | Date and outlet only | G04 A01 |
| K11 food cost rate | 100 times K07 / K03 | L | G03 |
| K13 loss input only | Sum waste.cost_numerator / cost_denominator / 100000, by occurred_at. Link outlet via movement or prep_batch once | Incident, date and outlet | G04 |
| K27 menu contribution | K08 by dish.id or dish.category_id using release assignment | L | G05 B02 |
| K29 volume and peaks | Sum order_line.qty in portions. Rank tied local_time or calendar buckets by distinct tickets. A2 separately sums daily_demand.servings on observed dates | L, local bucket or A2 product-day | B06 B02 |
| K30 concessions and cancellations | D and R separately. Count cancelled sales_order.id by ordered_on independent of service totals | L for money, S dimensions for cancellations | B05 |
| K33 operating charges | Sum expense.amount by incurred_on and kind, subtract reversals. Separate shrinkage uses negative movement.signed_qty times stock_lot.unit_cost for adjustment.reason shrinkage | Posting, date and outlet | G04 |

Supporting diagnostics derive from these same populations. Discount and refund frequencies use tickets with a positive amount divided by eligible tickets. Average discount uses discounted tickets. Effective discount uses gross, and refunded value uses discounted gross. Partial and full compare aggregate posted credit with positive discounted consideration. Operating margin uses K10 over K03. These descriptive percentages carry no causal or statutory interpretation. Tax is reported separately. A1 only supports accepted header and item-row evidence, with unverified money and fulfilment. No A1 ranking. A2 has no transactions, hourly data, costs or sales. Neither public source supplies operating KPIs.

## Calendar and precision

Weeks begin Monday. Group labels are calendar starts and returned bounds clip to the query. Empty covered B periods admit additive zero. Missing or partial B coverage disables the affected period. Public partial periods report observations only. Peaks retain ties. Month-of-year and weekday comparisons describe aggregate historical activity, without normalizing for differing numbers of dates.

The default comparison is the immediately preceding equal number of local dates. Month and year use calendar shifts. Whole calendar months compare to their whole predecessors even if lengths differ. Other windows require matching day numbers, equal length and no overlap. An unmatched leap day produces NONCOMPARABLE_DATES. No percent or insight without comparable coverage and positive prior revenue.

PostgreSQL aggregates numeric amounts. Python combines exact fractions by batch yield or loss denominator. Final display uses six decimals, nearest even. For verification round only the independent final figure. Summing displayed subgroups can differ on fractional costs. No new allocation policy. Dish categories are release assignments with no historical effective-date series.

## Coverage and attribution

B coverage requires each selected outlet-date with service family, segment all and state complete or closed. The pinned ETL validates complete concession, serving, expense and stock controls for these immutable scenarios. This inference must be reassessed for any future writer. A committed receipt and release fingerprint are required. Only the final revision is supported. A partial product scope can answer qualifying-order counts but cannot answer K05. Menu rankings include observed sales only. Contributions use net revenue or the respective concession type. Expense rows require an outlet. Common expenses have no event link and cannot be assigned to a segment. Event expenses are a component of K33 visible independently for catering. Never add them to K33. No segment operating result is inferred from direct expenses.

K29 for A2 measures observed servings across selected products and dates. Partial sums never fill a gap. Only a complete A2 interval supports peak ranking. A1 item counts are accepted rows, not quantities. Headers without items count zero original item occurrences, regardless of later quarantine. No inferred sale or peak for A1. The [API](API_SPEC.md#historical-analytics) includes the release limitations and measured coverage.

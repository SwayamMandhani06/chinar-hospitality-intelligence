# KPI contract v1 · proposed management reporting

This is the single calculation contract for services, reports and acceptance tests. It is a management model for the review. It makes no statutory accounting claim. Formulas use [canonical fields](DATA_DICTIONARY.md). Each row inherits the following rules, including cancellation, refund, missing-value and divisor behaviour.

## Rules for every measure

1. Select one dataset, revision and metric version. Periods use local business dates **[from, to)**. Weeks start Monday, months and years use the calendar. Sum contributions before division. Never average child percentages or sum overlapping distinct counts. Round only final displays. A money result requires one verified currency and compatible bases throughout.
2. **S** means service-date window, outlet and segment. Dish/category filters apply to line measures only. A ticket measure under product filtering is unavailable unless explicitly named a qualifying-ticket count. **P** means physical occurrence date, outlet and relevant ingredient, batch or dish. **I** means outlet, ingredient and cutoff or period. **C** means S plus stable customer, without product filters. **E** means delivered event by service date, outlet, event type and event ID. Stock has no segment split. P and operating costs allow segment filtering only with complete attribution. Reject unsupported filters or return a reason. Never ignore them.
3. **Sales rule** applies to S, C and E. Include completed fulfilled orders only. Exclude open and cancelled tickets. Use positive gross before concessions excluding taxes, tips and deposits. Allocate each order discount once across eligible lines proportional to gross, cap at eligible value and allocate rounding residuals deterministically. A nonzero discount with zero eligible gross is invalid. A coupon represented as a negative line must be mapped once. Aggregate posted tax-exclusive refund amounts per original line through the selected as-of cutoff, capped at its discounted consideration. Restate the original service period. Later credits can change a later revision. Fully refunded fulfilled tickets still count in order count, AOV and customer frequency, and retain their consumed food cost. Ignore pending or void credits. Preserve the original price and quantity.
4. **Physical rule** applies to P, I and all cost inputs. Cancellations and refunds never reverse actual production, disposal, labour or stock automatically. A documented return or correction requires its own posting. Expenses and incurred losses on cancelled events remain period costs even though the event earns no sales. Cancellations release unconsumed reservations. Reject duplicated reversals.
5. **Unknown rule** applies to each required input and underlying measure. If required fields, keys, status meanings, attribution, coverage, units, cost basis or dates are missing or inconsistent, return null and a reason. No silent row dropping. A proven complete empty window may yield zero for additive facts and counts. Absent discounts or refunds count as zero only with explicit source evidence of none or non-applicability. No data outside coverage. A ratio with zero or negative denominator is unavailable, including zero guests or prior revenue. For non-ratios a divisor is irrelevant. Blank values never mean zero.
6. Inputs below are additional to scope, keys, status, time and coverage. Ratios use the same scope in numerator and denominator unless an explicit comparison period is stated. Actual amounts must be reconciled to a verified currency. A monetary field with unknown currency does not disable counts.

## Measures and required fields

| ID and measure | Formula and required inputs | Grain, unit and filters | Additional exclusions and double-counting guard |
|---|---|---|---|
| K01 Gross sales | Sum gross_amount or verified qty × unit_price before discounts | Line → S, money | Choose one representation. No payment totals, coupon items or header copies. A net-only price cannot establish gross. |
| K02 Net sales | K01 − sum discount_amount − sum posted refund.amount by line | Line → S, money | Require complete concession coverage. Never subtract amounts already embedded in a net value. |
| K03 Revenue | K02 for all fulfilled restaurant and billed catering lines in scope | S, money | Same measure under a business label. Never add quotes, guest deposits, payment tenders or event headers. |
| K04 Distinct order count | Count distinct scoped sales_order.id with at least one fulfilled line | Ticket → S, orders | Verified ticket key essential. Reused receipt numbers across stores or dates stay distinct. |
| K05 Average order value | K03 ÷ K04 | S, money/order | Require whole-ticket scope. Credits reduce numerator only. |
| K06 Revenue growth | 100 × (current K03 − prior K03) ÷ prior K03 | S, % | Default prior is immediately preceding equal number of local dates. Identical non-date filters, full comparable coverage and positive prior required. Label both intervals. |
| K07 Food cost of goods sold | Sum served_portions × batch food cost per portion, or verified actual_food_cost per fulfilled line | Served line → S, money | One basis per line. Exclude unserved waste, purchases, packaging, taxes, labour and theoretical recipe costs. No financial refund reversal. |
| K08 Gross profit | K03 − K07 | S, money | Label as gross profit after food cost. Require matched coverage. Negative results allowed. |
| K09 Gross profit margin | 100 × K08 ÷ K03 | S, % | No margin at zero net revenue. Never sum dish margins. |
| K10 Operating profit | K08 − incurred operating expenses − K13 − inventory shrinkage expense | S with occurrence dates for charges, money | Require complete expense, loss and adjustment classification. Count direct and overhead costs once. Do not also subtract event totals, stock purchases or unserved ending stock. No unallocated segment estimates. |
| K11 Food cost percentage | 100 × K07 ÷ K03 | S, % | Food served only. K09 + K11 = 100 before rounding where defined. |
| K12 Prepared food waste percentage | 100 × sum discarded portions from selected batches ÷ sum prepared_portions of those batches | P by preparation date, dish and comparable portion unit, % | Closed cohorts only, all dispositions known through as-of. Group discards by batch before joining yield. No raw waste or mixing mass with portions. |
| K13 Waste cost | Sum raw loss qty × lot unit_cost plus sum prepared waste qty × batch food cost per portion | P by loss date and stage, money | One incident per disposal. Raw movement and its waste detail are one loss. Prepared discards cause no second stock issue. Require both stages for combined total. |
| K14 Inventory balance | Sum signed_qty from evidenced opening through cutoff, including receipts, issues, raw waste, adjustments and linked reversals | I by lot → ingredient, base unit on hand | Include opening once, no double subtraction of issues or disposals. Never add unlike quantities. Reservations affect availability only. |
| K15 Raw inventory turnover | Food issue value in period ÷ mean daily closing food stock value across all calendar days | I for period, turns/period | Numerator is priced consumption into preparation, excluding raw loss. Same ingredient set on both sides. Need complete opening, daily closes including inactive days and costs. No annualization. |
| K16 Reorder point | Trailing mean daily ordinary usage × lead_days + safety_qty | I at cutoff per ingredient, base unit | Require 28 complete prior calendar days, policy and consistent event attribution. Exclude event issues already planned separately. Zero lead days allowed. |
| K17 Customer recency | Exclusive window end date − latest eligible business_date in window | C per customer, days | Last included day gives one day. No dated qualifying purchase means unavailable. No anonymous households. |
| K18 Customer frequency | Count distinct qualifying order IDs per identified customer | C per window, orders | No line or tender counts. Unknown identity excluded with coverage reported. |
| K19 Customer monetary value | Sum K02 for that customer's eligible lines | C per window, money | No cross-currency aggregation. Credit cutoff matches customer snapshot. |
| K20 Event revenue per guest | Event K03 ÷ actual_guests | E, money/attendee | Collapse billed orders per event first. Never use expected guests as a fallback. |
| K21 Event cost per guest | Event direct cost ÷ actual_guests | E, money/attendee | Sum documented attributable costs once per event, with actual attendance recorded once. |

## Supporting calculations

| ID and measure | Formula and inputs | Grain, unit, scope and safeguards |
|---|---|---|
| K22 Food stock value | Sum K14 per food lot × actual landed unit_cost | I, money. Require every included nonzero lot priced. A lot expiry flags risk, disposal requires a posting. |
| K23 Inventory usage | Sum magnitude of production issues net of linked corrections | I, base unit or value at lot cost. Separate raw waste and adjustments. Ordinary usage excludes event-specific issues. |
| K24 Low stock and replenishment | Position = usable on-hand + confirmed open supply due within lead time − outstanding confirmed reservations. Alert when position ≤ K16. Suggested order = max(0, K16 + mean daily ordinary usage × review_days − position), rounded up to pack_qty. | I, base units and packs. Use unexpired lots through planned use, remaining deliveries and unconsumed bookings once. Require positive pack size and complete policy and coverage. Show expiry alerts by lot, date and remaining quantity only when known. |
| K25 Event direct cost and profit | Event K07 + event-attributed K13 + direct nonfood expense allocations. Profit = event K03 − that cost. | E, money. Match all incurred costs to delivered event regardless of posting day. Exclude unallocated overhead. Event profit is a contribution measure, never added to consolidated profit. |
| K26 Attendance variance | actual_guests − expected_guests. Rate = 100 × difference ÷ expected_guests. | E, people and %. Require both counts, rate only for positive expected attendance. |
| K27 Menu contribution | Dish K03 − dish K07 | S per dish/category, money. Exclude unallocated overhead. Require complete line discount and food allocation. |
| K28 Repeat rate and average spend | 100 × customers with K18 ≥ 2 ÷ identified purchasing customers. Spend per customer = sum K19 ÷ same population. Ticket spend per person = K19 ÷ K18. | C, % and money. Report identified tickets ÷ K04 as coverage. Suppress when identity unavailable. Rank preferences by fulfilled quantities per customer and dish with ties disclosed. |
| K29 Volume and peaks | Sum fulfilled qty for comparable serving units, or sum daily_demand.servings for a separate benchmark. Rank complete local time buckets by distinct orders, or by servings under an explicit label. | S, units or orders. Never sum both sources. Show tied maxima, omit hourly analysis without observed local times. Financial credits do not erase fulfilment. |
| K30 Concessions and cancellations | Sum allocated discounts and posted credits separately. Count distinct cancelled tickets by order date and status. | Money by S for concessions, ticket count by cancellation cohort's order date and outlet/segment. Cancelled tickets excluded from K01–K05. Require explicit status and order dates. |
| K31 Ingredient requirement | Sum planned or forecast dish portions × converted recipe input_qty ÷ yield_portions per effective recipe | Event or forecast period, ingredient base unit. No pack rounding until purchasing. Require positive yield and complete mapping. Separate confirmed event plans from ordinary projections. |
| K32 Raw and prepared losses | Sum incident qty by reason and stage. Raw loss rate = 100 × raw waste ÷ (raw waste + net issues into production). | P by incident date, base unit per ingredient or portions per dish. Rate uses same outlet/ingredient and dates. Never add raw and prepared quantities. K12 uses a different cohort. |
| K33 Operating expenses | Sum incurred direct and overhead amounts net of documented reversals. Inventory shrinkage expense is separately the value of verified non-waste loss adjustments net of their reversals. | Outlet/period, money. Use either original expense or complete scoped allocations. Reconcile unclassified stock differences before K10. |
| K34 Production reconciliation | Actual batch food cost = sum net food issue quantities valued at lot cost. Per portion = batch food cost ÷ prepared_portions. Remaining = prepared − served − discarded. | P by batch, money and portions. Reject negative remaining. Closed batches require zero remaining. Incomplete costing disables dependent money results. |

## Interpretation and evidence

Use K03 for revenue trends and segment mix and K29 for demand. Require matching source coverage before ranking or comparing. Incomplete periods carry a conspicuous coverage flag and cannot support growth. Show loss trends by reason and stage. Recommend reviewing the highest-cost observed recurring loss only with comparable complete periods and contributing incident counts. Show inputs and the rule, never invented savings or a causal claim. A valid comparison with no material change should say so, and unsupported comparisons produce no insight.

Reconcile at full precision. One split ticket remains one order. An event order contributes just once. Every priced food issue must resolve to served cost, discarded prepared cost or remaining batch value. Raw disposal is separate. Ratio tests must include empty cohorts, missing costs, zero attendance, late credits, cancelled events with expenses and several refund rows on one line.

## Phase 02 application notes

Definitions remain unchanged. B sales and expenses use integer paise. Food lot rates are milli-paise per base unit. Multiply quantities before allocating and keep exact fractions through K07, K13 and K34. Sum the numerator/denominator values per loss, never denominators. Round final INR only. The terminal stock snapshot checks K14 and contributes no movement. B purchasing is a simulator heuristic, separate from K16 and K24 recommendations. A1 header arithmetic alone cannot establish K03 or K07. A2 supports observed-date K29 by product only, with incomplete windows flagged.

## Import controls

Phase 04 compares stored B line gross, concessions, tax and posted credits with exact source controls. The net control is K01 less discounts and posted credits for the entire imported scenario. No tax, quote or event total enters it. Direct and overhead expenses remain separate from stock adjustments. Issues consume inventory once, raw loss links to its posting and prepared discard draws only on produced portions. Validation uses the original waste fraction. A1 nominal controls and A2 servings do not supply revenue. These are consistency checks only. No application reporting view is implemented.

## Reporting implementation

The [implementation matrix](ANALYTICS.md) maps these definitions to scoped read queries. B uses posted amounts and served batch allocations from the committed snapshot. K10 includes costs incurred on dates with no revenue. Phase 06 used K13 as a K10 input. The [operational matrix](OPERATIONS.md#implementation-matrix) adds K12–K16, K20–K26, K31, K32 and K34 reads and documents their scope. K13 remains a single K10 deduction. No accounting formula changed.

## Forecast interpretation

[H01-H07](FORECASTING.md) use K29 fulfilled portions in simulation or observed serving counts in A2. A rejected request flags possible constraint only. H03 models mature K03 directly in INR. This simulated series closes on the sale date with posted credits capped at net line value. Late settlement disables this target. Predicted amounts never enter actual K03 or profit.

K31 multiplies daily ordinary dish estimates by base inputs per yielded portion. K16 remains the historical policy comparator. The forecast scenario replaces only the lead demand with the sum of daily requirements, adds safety and compares against usable through-lead stock plus confirmed due less reservations. Round positive shortfalls up to whole packs. No review-day uplift or automatic purchases. Prediction errors are measured on unrounded values with actual minus forecast as the signed convention.

## Customer intelligence

K17-K19 and K28 use [customer scope and denominators](CUSTOMER_INTELLIGENCE.md#scope-and-eligibility). Look back before start within the same outlet and segment. The exclusive end also limits posted credits. Retention uses a complete later month and the original cohort denominator. Top-fifth share uses identified net revenue.

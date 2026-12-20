"""Orders and actual receipts use different time axes and separate aggregates."""

from ..analytics.metrics import display, ratio
from .common import MAX_ROWS, dimensions, envelope, period, rows
from .schemas import Procurement


def purchases(s, ctx, q, rid):
    # A line can arrive in several lots. Only completed lines inform delivery timing.
    sql = f"""
    WITH arrivals AS (
      SELECT purchase_line_id,sum(qty) AS qty,max(received_on) AS arrived
      FROM stock_lot WHERE received_on<:end AND purchase_line_id IS NOT NULL GROUP BY 1
    ), lines AS (
      SELECT l.*,o.ordered_on,o.due_on,o.status,a.arrived,coalesce(a.qty,0) AS delivered
      FROM purchase_line l JOIN purchase o ON o.id=l.purchase_id
      LEFT JOIN arrivals a ON a.purchase_line_id=l.id
      WHERE o.ordered_on>=:start AND o.ordered_on<:end
      {dimensions(q, "l", "ingredient_id", "supplier_id", "outlet_id")}
    ), order_groups AS (
      SELECT {period(q, "ordered_on")} AS period,outlet_id,ingredient_id,supplier_id,
        count(DISTINCT purchase_id) AS orders,
        count(DISTINCT purchase_id) FILTER(WHERE status='cancelled') AS cancelled,
        count(*) FILTER(WHERE delivered>0 AND delivered<ordered_qty) AS partial,
        coalesce(sum(ordered_qty) FILTER(WHERE status<>'cancelled'),0) AS ordered,
        coalesce(sum(ordered_qty-delivered) FILTER(WHERE status<>'cancelled'),0) AS outstanding,
        count(*) FILTER(WHERE delivered=ordered_qty) AS completed,
        sum(arrived-ordered_on) FILTER(WHERE delivered=ordered_qty) AS lead_sum,
        count(due_on) FILTER(WHERE delivered=ordered_qty) AS dated_deliveries,
        count(*) FILTER(WHERE delivered=ordered_qty AND arrived<=due_on) AS timely
      FROM lines GROUP BY 1,2,3,4
    ), lot_groups AS (
      SELECT {period(q, "received_on")} AS period,outlet_id,ingredient_id,supplier_id,
        count(*) AS receipts,sum(qty) AS received,
        CASE WHEN count(unit_cost)=count(*) THEN sum(qty*unit_cost) END AS spend
      FROM stock_lot l WHERE purchase_line_id IS NOT NULL AND received_on>=:start
        AND received_on<:end {dimensions(q, "l", "ingredient_id", "supplier_id", "outlet_id")}
      GROUP BY 1,2,3,4
    )
    SELECT period,outlet_id,ingredient_id,supplier_id,i.name,u.symbol AS unit,
      coalesce(orders,0) AS orders,coalesce(ordered,0) AS ordered,coalesce(partial,0) AS partial,
      coalesce(cancelled,0) AS cancelled,coalesce(outstanding,0) AS outstanding,
      coalesce(received,0) AS received,coalesce(receipts,0) AS receipts,
      CASE WHEN receipts IS NULL THEN 0 ELSE spend END AS spend,coalesce(completed,0) AS completed,
      coalesce(dated_deliveries,0) AS dated_deliveries,lead_sum,timely
    FROM order_groups FULL JOIN lot_groups USING(period,outlet_id,ingredient_id,supplier_id)
    JOIN ingredient i ON i.id=ingredient_id JOIN unit u ON u.id=i.unit_id
    ORDER BY 1,2,3,4 LIMIT {MAX_ROWS + 1}"""
    items = []
    for r in rows(s, sql, q.model_dump()):
        reasons = []
        if r["spend"] is None:
            reasons.append("MISSING_LOT_COST")
        if not r["completed"]:
            reasons.append("NO_COMPLETE_DELIVERIES")
        if r["dated_deliveries"] < r["completed"]:
            reasons.append("MISSING_DUE_DATE")
        items.append(
            Procurement(
                **r,
                mean_lead_days=display(ratio(r["lead_sum"], r["completed"], 1)),
                on_time_pct=display(ratio(r["timely"], r["dated_deliveries"])),
                reasons=reasons,
            )
        )
    return envelope(
        ctx,
        q,
        rid,
        q.start,
        q.end,
        items,
        "ORDER_COHORT_AS_OF_WINDOW_END",
        "RECEIPT_DATE_SPEND",
        "DELIVERY_SAMPLE_IS_COMPLETED_LINES",
    )

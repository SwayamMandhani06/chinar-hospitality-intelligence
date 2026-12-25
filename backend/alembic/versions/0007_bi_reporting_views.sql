CREATE VIEW v_bi_dim_dataset WITH (security_invoker = true) AS
SELECT
    d.dataset_id,
    d.name,
    d.source_type,
    d.version,
    d.currency,
    d.timezone,
    d.units,
    d.revision,
    d.status,
    d.source_at,
    d.limitations,
    cov.coverage_start,
    cov.coverage_end
FROM dataset d
LEFT JOIN (
    SELECT
        dataset_id,
        min(business_date) AS coverage_start,
        max(business_date) AS coverage_end
    FROM coverage
    GROUP BY dataset_id
) cov ON cov.dataset_id = d.dataset_id;

CREATE VIEW v_bi_dim_outlet WITH (security_invoker = true) AS
SELECT
    dataset_id,
    id AS outlet_id,
    name AS outlet_name,
    timezone
FROM outlet;

CREATE VIEW v_bi_dim_category WITH (security_invoker = true) AS
SELECT
    dataset_id,
    id AS category_id,
    name AS category_name
FROM category;

CREATE VIEW v_bi_dim_dish WITH (security_invoker = true) AS
SELECT
    d.dataset_id,
    d.id AS dish_id,
    d.name AS dish_name,
    coalesce(d.category_id, 0) AS category_id,
    coalesce(c.name, 'Uncategorized') AS category_name,
    d.serving_unit,
    d.unit_price,
    d.revision AS dish_revision
FROM dish d
LEFT JOIN category c
    ON c.dataset_id = d.dataset_id AND c.id = d.category_id;

CREATE VIEW v_bi_dim_ingredient WITH (security_invoker = true) AS
SELECT
    i.dataset_id,
    i.id AS ingredient_id,
    i.name AS ingredient_name,
    i.material_kind,
    i.unit_id,
    u.symbol AS unit_symbol
FROM ingredient i
JOIN unit u
    ON u.dataset_id = i.dataset_id AND u.id = i.unit_id;

CREATE VIEW v_bi_dim_date WITH (security_invoker = true) AS
WITH all_dates AS (
    SELECT dataset_id, business_date AS date_key FROM coverage
    UNION
    SELECT dataset_id, business_date AS date_key FROM sales_order
    UNION
    SELECT dataset_id, ordered_on AS date_key FROM sales_order WHERE ordered_on IS NOT NULL
    UNION
    SELECT dataset_id, incurred_on AS date_key FROM expense
    UNION
    SELECT dataset_id, service_date AS date_key FROM event
    UNION
    SELECT dataset_id, CAST(occurred_at AT TIME ZONE 'Asia/Kolkata' AS date) AS date_key FROM waste
    UNION
    SELECT dataset_id, CAST(effective_at AT TIME ZONE 'Asia/Kolkata' AS date) AS date_key FROM movement
)
SELECT
    dataset_id,
    date_key,
    CAST(extract(year FROM date_key) AS integer) AS year,
    CAST(extract(quarter FROM date_key) AS integer) AS quarter,
    CAST(extract(month FROM date_key) AS integer) AS month_num,
    to_char(date_key, 'YYYY-MM') AS year_month,
    to_char(date_key, 'Mon YYYY') AS month_label,
    CAST(date_trunc('week', date_key) AS date) AS week_start,
    CAST(extract(isodow FROM date_key) AS integer) AS iso_weekday,
    trim(to_char(date_key, 'Day')) AS weekday_name,
    (extract(isodow FROM date_key) >= 6) AS is_weekend
FROM all_dates;

CREATE VIEW v_bi_dim_customer WITH (security_invoker = true) AS
SELECT
    dataset_id,
    id AS customer_id,
    pseudonym AS customer_code
FROM customer;

CREATE VIEW v_bi_fact_sales_lines WITH (security_invoker = true) AS
WITH line_credits AS (
    SELECT
        dataset_id,
        line_id,
        sum(amount) AS paid_refund
    FROM refund
    WHERE status = 'posted'
    GROUP BY dataset_id, line_id
),
line_cogs AS (
    SELECT
        v.dataset_id,
        v.line_id,
        sum(v.served_portions) AS served_portions,
        bool_and(b.food_cost IS NOT NULL AND b.prepared_portions > 0) AS cost_complete,
        sum((v.served_portions::numeric * b.food_cost) / b.prepared_portions) AS batch_food_cost
    FROM serving v
    JOIN prep_batch b
        ON b.dataset_id = v.dataset_id AND b.id = v.batch_id
    GROUP BY v.dataset_id, v.line_id
)
SELECT
    l.dataset_id,
    l.id AS line_id,
    l.order_id,
    o.outlet_id,
    o.customer_id,
    o.event_id,
    o.business_date,
    o.ordered_on,
    CAST(extract(hour FROM o.local_time) AS integer) AS local_hour,
    o.segment,
    o.channel,
    o.status AS order_status,
    l.dish_id,
    coalesce(d.category_id, 0) AS category_id,
    l.qty,
    l.unit_price,
    coalesce(l.gross_amount, l.qty * l.unit_price) AS gross_amount,
    coalesce(l.discount_amount, 0::numeric(20, 6)) AS discount_amount,
    coalesce(l.tax_amount, 0::numeric(20, 6)) AS tax_amount,
    least(
        coalesce(rc.paid_refund, 0::numeric(20, 6)),
        greatest(coalesce(l.gross_amount, l.qty * l.unit_price) - coalesce(l.discount_amount, 0::numeric(20, 6)), 0)
    ) AS refund_amount,
    coalesce(l.gross_amount, l.qty * l.unit_price)
        - coalesce(l.discount_amount, 0::numeric(20, 6))
        - least(
            coalesce(rc.paid_refund, 0::numeric(20, 6)),
            greatest(coalesce(l.gross_amount, l.qty * l.unit_price) - coalesce(l.discount_amount, 0::numeric(20, 6)), 0)
        ) AS net_revenue,
    CASE
        WHEN o.status <> 'completed' THEN 0::numeric(20, 6)
        WHEN l.cost_basis = 'actual' THEN l.actual_food_cost
        WHEN l.cost_basis = 'batch' AND lc.cost_complete AND lc.served_portions = l.qty THEN lc.batch_food_cost
        ELSE NULL
    END AS served_food_cost,
    CASE
        WHEN o.status <> 'completed' THEN NULL
        WHEN l.cost_basis = 'actual' AND l.actual_food_cost IS NOT NULL THEN
            coalesce(l.gross_amount, l.qty * l.unit_price)
            - coalesce(l.discount_amount, 0::numeric(20, 6))
            - least(
                coalesce(rc.paid_refund, 0::numeric(20, 6)),
                greatest(coalesce(l.gross_amount, l.qty * l.unit_price) - coalesce(l.discount_amount, 0::numeric(20, 6)), 0)
            ) - l.actual_food_cost
        WHEN l.cost_basis = 'batch' AND lc.cost_complete AND lc.served_portions = l.qty THEN
            coalesce(l.gross_amount, l.qty * l.unit_price)
            - coalesce(l.discount_amount, 0::numeric(20, 6))
            - least(
                coalesce(rc.paid_refund, 0::numeric(20, 6)),
                greatest(coalesce(l.gross_amount, l.qty * l.unit_price) - coalesce(l.discount_amount, 0::numeric(20, 6)), 0)
            ) - lc.batch_food_cost
        ELSE NULL
    END AS gross_profit
FROM order_line l
JOIN sales_order o
    ON o.dataset_id = l.dataset_id AND o.id = l.order_id
JOIN dish d
    ON d.dataset_id = l.dataset_id AND d.id = l.dish_id
LEFT JOIN line_credits rc
    ON rc.dataset_id = l.dataset_id AND rc.line_id = l.id
LEFT JOIN line_cogs lc
    ON lc.dataset_id = l.dataset_id AND lc.line_id = l.id;

CREATE VIEW v_bi_fact_sales_orders WITH (security_invoker = true) AS
WITH line_agg AS (
    SELECT
        dataset_id,
        order_id,
        count(*) AS line_count,
        sum(qty) AS portions_sold,
        sum(gross_amount) AS line_gross,
        sum(discount_amount) AS line_discount,
        sum(tax_amount) AS line_tax,
        sum(refund_amount) AS line_refund,
        sum(net_revenue) AS line_net_revenue,
        bool_and(served_food_cost IS NOT NULL) AS cogs_known,
        sum(served_food_cost) AS line_food_cost
    FROM v_bi_fact_sales_lines
    GROUP BY dataset_id, order_id
)
SELECT
    o.dataset_id,
    o.id AS order_id,
    o.ticket_key,
    o.outlet_id,
    o.customer_id,
    o.event_id,
    o.business_date,
    o.ordered_on,
    CAST(extract(hour FROM o.local_time) AS integer) AS local_hour,
    o.segment,
    o.channel,
    o.status,
    CASE WHEN o.status = 'completed' THEN 1 ELSE 0 END AS completed_order_count,
    CASE WHEN o.status = 'cancelled' THEN 1 ELSE 0 END AS cancelled_order_count,
    coalesce(la.line_count, 0) AS line_count,
    coalesce(la.portions_sold, 0) AS portions_sold,
    coalesce(la.line_gross, o.gross, 0) AS gross_amount,
    coalesce(la.line_discount, o.discount, 0) AS discount_amount,
    coalesce(la.line_tax, o.tax, 0) AS tax_amount,
    coalesce(la.line_refund, 0) AS refund_amount,
    CASE WHEN o.status = 'completed' THEN coalesce(la.line_net_revenue, 0) ELSE 0 END AS net_revenue,
    CASE WHEN o.status = 'completed' AND la.cogs_known THEN la.line_food_cost ELSE NULL END AS served_food_cost,
    CASE
        WHEN o.status = 'completed' AND la.cogs_known
        THEN coalesce(la.line_net_revenue, 0) - la.line_food_cost
        ELSE NULL
    END AS gross_profit
FROM sales_order o
LEFT JOIN line_agg la
    ON la.dataset_id = o.dataset_id AND la.order_id = o.id;

CREATE VIEW v_bi_fact_inventory_movements WITH (security_invoker = true) AS
SELECT
    m.dataset_id,
    m.id AS movement_id,
    m.outlet_id,
    m.ingredient_id,
    m.lot_id,
    CAST(m.effective_at AT TIME ZONE 'Asia/Kolkata' AS date) AS effective_date,
    m.effective_at,
    m.kind,
    CASE
        WHEN m.reversal_of IS NULL THEN m.kind
        ELSE orig.kind
    END AS basis_kind,
    m.signed_qty,
    l.unit_cost,
    CASE WHEN l.unit_cost IS NOT NULL THEN m.signed_qty * l.unit_cost ELSE NULL END AS valued_amount,
    m.batch_id,
    CASE
        WHEN m.batch_id IS NOT NULL OR orig.batch_id IS NOT NULL THEN
            CASE WHEN b.event_id IS NULL THEN 'restaurant' ELSE 'catering' END
        ELSE NULL
    END AS segment
FROM movement m
JOIN stock_lot l
    ON l.dataset_id = m.dataset_id AND l.id = m.lot_id
LEFT JOIN movement orig
    ON orig.dataset_id = m.dataset_id AND orig.id = m.reversal_of
LEFT JOIN prep_batch b
    ON b.dataset_id = m.dataset_id AND b.id = coalesce(m.batch_id, orig.batch_id);

CREATE VIEW v_bi_fact_inventory_lots WITH (security_invoker = true) AS
WITH lot_bal AS (
    SELECT
        dataset_id,
        lot_id,
        sum(signed_qty) AS closing_qty,
        max(CAST(effective_at AT TIME ZONE 'Asia/Kolkata' AS date)) AS last_movement_date
    FROM movement
    GROUP BY dataset_id, lot_id
),
latest_day AS (
    SELECT
        dataset_id,
        max(CAST(effective_at AT TIME ZONE 'Asia/Kolkata' AS date)) AS as_of_date
    FROM movement
    GROUP BY dataset_id
)
SELECT
    l.dataset_id,
    l.id AS lot_id,
    l.policy_id,
    l.outlet_id,
    l.ingredient_id,
    l.supplier_id,
    l.received_on,
    l.expiry_date,
    ld.as_of_date,
    l.qty AS received_qty,
    coalesce(lb.closing_qty, 0) AS closing_qty,
    (l.expiry_date IS NOT NULL AND ld.as_of_date IS NOT NULL AND l.expiry_date <= ld.as_of_date) AS is_expired,
    CASE
        WHEN l.expiry_date IS NOT NULL AND ld.as_of_date IS NOT NULL AND l.expiry_date <= ld.as_of_date THEN 0
        ELSE coalesce(lb.closing_qty, 0)
    END AS usable_qty,
    l.unit_cost,
    CASE
        WHEN l.unit_cost IS NOT NULL THEN coalesce(lb.closing_qty, 0) * l.unit_cost
        ELSE NULL
    END AS closing_value
FROM stock_lot l
LEFT JOIN lot_bal lb
    ON lb.dataset_id = l.dataset_id AND lb.lot_id = l.id
LEFT JOIN latest_day ld
    ON ld.dataset_id = l.dataset_id;

CREATE VIEW v_bi_fact_catering_events WITH (security_invoker = true) AS
WITH billed AS (
    SELECT
        dataset_id,
        event_id,
        sum(completed_order_count) AS bill_count,
        sum(discount_amount) AS discount_amount,
        sum(refund_amount) AS refund_amount,
        sum(net_revenue) AS billed_revenue,
        bool_and(served_food_cost IS NOT NULL OR completed_order_count = 0) AS cogs_known,
        sum(coalesce(served_food_cost, 0)) AS served_food_cost
    FROM v_bi_fact_sales_orders
    WHERE event_id IS NOT NULL AND status = 'completed'
    GROUP BY dataset_id, event_id
),
event_waste AS (
    SELECT
        b.dataset_id,
        b.event_id,
        sum(w.cost_numerator::numeric / w.cost_denominator / 100000) AS prepared_loss_cost
    FROM waste w
    JOIN prep_batch b
        ON b.dataset_id = w.dataset_id AND b.id = w.batch_id
    WHERE b.event_id IS NOT NULL
    GROUP BY b.dataset_id, b.event_id
),
direct_expenses AS (
    SELECT
        dataset_id,
        event_id,
        sum(CASE WHEN reversal_of IS NULL THEN amount ELSE -amount END) AS direct_expense_amount
    FROM expense
    WHERE event_id IS NOT NULL
    GROUP BY dataset_id, event_id
)
SELECT
    e.dataset_id,
    e.id AS event_id,
    e.outlet_id,
    e.customer_id,
    e.booking_date,
    e.decision_date,
    e.service_date,
    e.event_type,
    e.status,
    e.expected_guests,
    e.actual_guests,
    CASE
        WHEN e.actual_guests IS NOT NULL THEN e.actual_guests - e.expected_guests
        ELSE NULL
    END AS guest_variance,
    e.quote,
    coalesce(bi.bill_count, 0) AS bill_count,
    coalesce(bi.discount_amount, 0) AS discount_amount,
    coalesce(bi.refund_amount, 0) AS refund_amount,
    coalesce(bi.billed_revenue, 0) AS billed_revenue,
    CASE WHEN bi.cogs_known OR bi.bill_count IS NULL THEN coalesce(bi.served_food_cost, 0) ELSE NULL END AS served_food_cost,
    coalesce(ew.prepared_loss_cost, 0) AS prepared_loss_cost,
    coalesce(de.direct_expense_amount, 0) AS direct_expense_amount,
    CASE
        WHEN bi.cogs_known OR bi.bill_count IS NULL THEN
            coalesce(bi.served_food_cost, 0) + coalesce(ew.prepared_loss_cost, 0) + coalesce(de.direct_expense_amount, 0)
        ELSE NULL
    END AS direct_total_cost,
    CASE
        WHEN bi.cogs_known OR bi.bill_count IS NULL THEN
            coalesce(bi.billed_revenue, 0) - (coalesce(bi.served_food_cost, 0) + coalesce(ew.prepared_loss_cost, 0) + coalesce(de.direct_expense_amount, 0))
        ELSE NULL
    END AS event_contribution,
    CASE
        WHEN e.status = 'delivered' AND e.actual_guests > 0 AND coalesce(bi.billed_revenue, 0) > 0
        THEN bi.billed_revenue / e.actual_guests
        ELSE NULL
    END AS revenue_per_guest
FROM event e
LEFT JOIN billed bi
    ON bi.dataset_id = e.dataset_id AND bi.event_id = e.id
LEFT JOIN event_waste ew
    ON ew.dataset_id = e.dataset_id AND ew.event_id = e.id
LEFT JOIN direct_expenses de
    ON de.dataset_id = e.dataset_id AND de.event_id = e.id;

CREATE VIEW v_bi_fact_waste WITH (security_invoker = true) AS
SELECT
    w.dataset_id,
    w.id AS waste_id,
    CAST(w.occurred_at AT TIME ZONE 'Asia/Kolkata' AS date) AS occurred_date,
    w.occurred_at,
    coalesce(m.outlet_id, b.outlet_id) AS outlet_id,
    CASE WHEN w.movement_id IS NOT NULL THEN 'raw' ELSE 'prepared' END AS stage,
    w.reason,
    m.ingredient_id,
    b.dish_id,
    b.event_id,
    w.qty,
    w.unit,
    CASE
        WHEN w.cost_numerator IS NOT NULL AND w.cost_denominator > 0
        THEN (w.cost_numerator::numeric / w.cost_denominator) / 100000
        ELSE NULL
    END AS waste_cost_inr
FROM waste w
LEFT JOIN movement m
    ON m.dataset_id = w.dataset_id AND m.id = w.movement_id
LEFT JOIN prep_batch b
    ON b.dataset_id = w.dataset_id AND b.id = w.batch_id;

CREATE VIEW v_bi_fact_expenses WITH (security_invoker = true) AS
SELECT
    dataset_id,
    id AS expense_id,
    outlet_id,
    incurred_on,
    event_id,
    kind,
    CASE WHEN reversal_of IS NOT NULL THEN 'reversal' ELSE 'charge' END AS entry_type,
    CASE WHEN reversal_of IS NULL THEN amount ELSE -amount END AS signed_amount
FROM expense;

CREATE VIEW v_bi_fact_shrinkage WITH (security_invoker = true) AS
SELECT
    m.dataset_id,
    m.id AS movement_id,
    m.outlet_id,
    m.ingredient_id,
    m.lot_id,
    CAST(m.effective_at AT TIME ZONE 'Asia/Kolkata' AS date) AS effective_date,
    coalesce(a.reason, 'unclassified') AS reason,
    m.signed_qty,
    l.unit_cost,
    CASE
        WHEN a.reason IS NOT DISTINCT FROM 'shrinkage'
         AND l.unit_cost IS NOT NULL
         AND (m.kind = 'reversal' OR m.signed_qty < 0)
        THEN -m.signed_qty * l.unit_cost
        ELSE NULL
    END AS shrinkage_cost_inr
FROM movement m
JOIN stock_lot l
    ON l.dataset_id = m.dataset_id AND l.id = m.lot_id
LEFT JOIN adjustment a
    ON a.dataset_id = m.dataset_id AND a.movement_id = coalesce(m.reversal_of, m.id)
WHERE m.kind IN ('adjustment', 'reversal');

CREATE VIEW v_bi_fact_forecasts WITH (security_invoker = true) AS
SELECT
    fr.dataset_id,
    fr.id AS forecast_run_id,
    mr.id AS model_run_id,
    fr.revision,
    (fr.revision = d.revision) AS is_current,
    mr.series,
    mr.outlet_id,
    mr.dish_id,
    mr.target,
    mr.grain,
    mr.segment,
    mr.model,
    mr.unit,
    mr.origin,
    fr.horizon,
    fr.created_at,
    CAST(
        COALESCE(pred.item->>'day', pred.item->>'date') AS date
    ) AS forecast_date,
    CAST(pred.item->>'value' AS numeric(20, 6)) AS predicted_value
FROM forecast_run fr
JOIN model_run mr
    ON mr.dataset_id = fr.dataset_id AND mr.id = fr.model_run_id
JOIN dataset d
    ON d.dataset_id = fr.dataset_id
CROSS JOIN LATERAL jsonb_array_elements(fr.predictions) AS pred(item);

CREATE VIEW v_bi_fact_customer_segments WITH (security_invoker = true) AS
SELECT
    sr.dataset_id,
    sr.id AS segment_run_id,
    sr.revision,
    (sr.revision = d.revision) AS is_current,
    sr.start_date,
    sr.cutoff,
    sr.outcome,
    sr.created_at,
    COALESCE(
        CAST(sr.evidence->>'selected_k' AS integer),
        jsonb_array_length(coalesce(sr.evidence->'profiles', '[]'::jsonb))
    ) AS chosen_k,
    COALESCE(
        CAST(sr.evidence->>'population' AS integer),
        CAST(sr.evidence->'coverage'->>'registered' AS integer)
    ) AS population,
    CAST(prof.item->>'cluster' AS integer) AS cluster_id,
    prof.item->>'label' AS cluster_label,
    CAST(prof.item->>'count' AS integer) AS customer_count,
    CAST(prof.item->>'revenue' AS numeric(20, 6)) AS cluster_revenue,
    COALESCE(
        CAST(prof.item->>'avg_recency_days' AS numeric(20, 6)),
        CAST(prof.item->'mean'->>0 AS numeric(20, 6))
    ) AS avg_recency_days,
    COALESCE(
        CAST(prof.item->>'avg_frequency' AS numeric(20, 6)),
        CAST(prof.item->'mean'->>1 AS numeric(20, 6))
    ) AS avg_frequency,
    COALESCE(
        CAST(prof.item->>'avg_monetary' AS numeric(20, 6)),
        CAST(prof.item->'mean'->>2 AS numeric(20, 6))
    ) AS avg_monetary
FROM segment_run sr
JOIN dataset d
    ON d.dataset_id = sr.dataset_id
CROSS JOIN LATERAL jsonb_array_elements(
    coalesce(sr.evidence->'profiles', '[]'::jsonb)
) AS prof(item);

CREATE VIEW v_bi_fact_customer_rfm WITH (security_invoker = true) AS
SELECT
    sa.dataset_id,
    sa.segment_run_id,
    (sa.revision = d.revision) AS is_current,
    sa.customer_id,
    c.pseudonym AS customer_code,
    sa.cluster AS cluster_id,
    sa.days AS recency_days,
    sa.orders AS frequency_orders,
    sa.monetary AS monetary_inr
FROM segment_assignment sa
JOIN dataset d
    ON d.dataset_id = sa.dataset_id
JOIN customer c
    ON c.dataset_id = sa.dataset_id AND c.id = sa.customer_id;

CREATE VIEW v_bi_reconciliation_summary WITH (security_invoker = true) AS
WITH sales_agg AS (
    SELECT
        dataset_id,
        sum(completed_order_count) AS completed_orders,
        sum(cancelled_order_count) AS cancelled_orders,
        sum(CASE WHEN status = 'completed' THEN gross_amount ELSE 0 END) AS gross_sales_inr,
        sum(CASE WHEN status = 'completed' THEN discount_amount ELSE 0 END) AS discounts_inr,
        sum(CASE WHEN status = 'completed' THEN refund_amount ELSE 0 END) AS refunds_inr,
        sum(net_revenue) AS net_revenue_inr,
        sum(CASE WHEN status = 'completed' THEN coalesce(served_food_cost, 0) ELSE 0 END) AS served_cogs_inr,
        sum(CASE WHEN status = 'completed' THEN coalesce(gross_profit, 0) ELSE 0 END) AS gross_profit_inr
    FROM v_bi_fact_sales_orders
    GROUP BY dataset_id
),
exp_agg AS (
    SELECT dataset_id, coalesce(sum(signed_amount), 0) AS expenses_inr
    FROM v_bi_fact_expenses
    GROUP BY dataset_id
),
waste_agg AS (
    SELECT dataset_id, coalesce(sum(waste_cost_inr), 0) AS waste_cost_inr
    FROM v_bi_fact_waste
    GROUP BY dataset_id
),
shrink_agg AS (
    SELECT dataset_id, coalesce(sum(shrinkage_cost_inr), 0) AS shrinkage_inr
    FROM v_bi_fact_shrinkage
    GROUP BY dataset_id
),
stock_agg AS (
    SELECT dataset_id, coalesce(sum(closing_value), 0) AS closing_stock_inr
    FROM v_bi_fact_inventory_lots
    GROUP BY dataset_id
)
SELECT
    d.dataset_id,
    d.name,
    d.revision,
    d.currency,
    d.coverage_start,
    d.coverage_end,
    coalesce(sa.completed_orders, 0) AS completed_orders,
    coalesce(sa.cancelled_orders, 0) AS cancelled_orders,
    coalesce(sa.gross_sales_inr, 0) AS gross_sales_inr,
    coalesce(sa.discounts_inr, 0) AS discounts_inr,
    coalesce(sa.refunds_inr, 0) AS refunds_inr,
    coalesce(sa.net_revenue_inr, 0) AS net_revenue_inr,
    coalesce(sa.served_cogs_inr, 0) AS served_cogs_inr,
    coalesce(sa.gross_profit_inr, 0) AS gross_profit_inr,
    coalesce(ea.expenses_inr, 0) AS expenses_inr,
    coalesce(wa.waste_cost_inr, 0) AS waste_cost_inr,
    coalesce(sha.shrinkage_inr, 0) AS shrinkage_inr,
    coalesce(sa.gross_profit_inr, 0)
        - coalesce(ea.expenses_inr, 0)
        - coalesce(wa.waste_cost_inr, 0)
        - coalesce(sha.shrinkage_inr, 0) AS operating_profit_inr,
    coalesce(sta.closing_stock_inr, 0) AS closing_stock_inr
FROM v_bi_dim_dataset d
LEFT JOIN sales_agg sa ON sa.dataset_id = d.dataset_id
LEFT JOIN exp_agg ea ON ea.dataset_id = d.dataset_id
LEFT JOIN waste_agg wa ON wa.dataset_id = d.dataset_id
LEFT JOIN shrink_agg sha ON sha.dataset_id = d.dataset_id
LEFT JOIN stock_agg sta ON sta.dataset_id = d.dataset_id;

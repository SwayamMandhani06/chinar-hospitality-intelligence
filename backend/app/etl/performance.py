"""A bounded workload chosen from real, scoped references. No planner overrides."""

from sqlalchemy import text

from app.database import scoped_session

from .storage import guard, runtime

QUERIES = {
    "inventory": """SELECT id,effective_at,signed_qty FROM movement WHERE outlet_id=:o
    AND ingredient_id=:i ORDER BY effective_at DESC,id DESC LIMIT 25""",
    "orders": """SELECT id,business_date FROM sales_order WHERE outlet_id=:o AND
    business_date BETWEEN :d AND cast(:d as date)+6 ORDER BY business_date LIMIT 100""",
    "lines": "SELECT id,qty FROM order_line WHERE order_id=:ticket",
    "customer": """SELECT id,business_date FROM sales_order WHERE customer_id=:customer
    ORDER BY business_date DESC LIMIT 25""",
    "menu": "SELECT order_id FROM order_line WHERE dish_id=:dish ORDER BY order_id DESC LIMIT 25",
    "events": """SELECT id,service_date FROM event WHERE outlet_id=:o AND service_date>=:d
    ORDER BY service_date LIMIT 25""",
    "batch": "SELECT id FROM import_batch WHERE manifest_hash=:digest AND status='committed'",
}


def plans(owner, engine, src):
    with scoped_session(owner, src.scope) as s:
        guard(s)
        for name in ("movement", "sales_order", "order_line", "event", "import_batch"):
            s.execute(text(f"ANALYZE public.{name}"))
    with runtime(engine, src) as s:
        params = dict(
            s.execute(
                text("""SELECT o.outlet_id AS o,o.business_date AS d,
            o.id AS ticket,o.customer_id AS customer,l.dish_id AS dish,
            (SELECT ingredient_id FROM movement WHERE outlet_id=o.outlet_id
             ORDER BY id LIMIT 1) AS i
            FROM sales_order o JOIN order_line l ON o.id=l.order_id
            WHERE o.customer_id IS NOT NULL ORDER BY o.id LIMIT 1""")
            )
            .mappings()
            .one()
        )
        params["digest"] = src.identity
        return {
            k: s.scalar(text("EXPLAIN (ANALYZE,BUFFERS,FORMAT JSON) " + sql), params)[0]
            for k, sql in QUERIES.items()
        }

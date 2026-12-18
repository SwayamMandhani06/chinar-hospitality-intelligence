"""COPY into a private temporary relation, then constrained INSERT under forced RLS."""

from time import perf_counter

from scripts.hospitality.validate import require
from sqlalchemy import text

from .storage import TABLES, scalar


def transfer(s, stage, write, chunk, progress):
    require(4096 <= chunk <= 16 * 1024**2, "chunk size")
    raw = s.connection().connection.driver_connection
    order = ["source_row", "issue"] + [t for t in TABLES if "source_key" in TABLES[t].c]
    # SQLAlchemy's dependency order also handles purchase, production and A1 parent edges.
    order = [t.name for t in TABLES["dataset"].metadata.sorted_tables if t.name in order]
    require(stage.columns.keys() <= set(order), "unknown target")
    copy_seconds = checks = 0
    for table in order:
        if table not in stage.columns:
            continue
        progress(f"{table} ({stage.counts[table]})")
        fields = stage.columns[table]
        require(set(fields) <= set(TABLES[table].c.keys()), "target columns")
        columns = ",".join(f'"{k}"' for k in fields)
        start = perf_counter()
        with raw.cursor() as cur:
            cur.execute(f"""CREATE TEMP TABLE incoming ON COMMIT DROP AS
                        SELECT {columns} FROM public.{table} WITH NO DATA""")
            with (
                cur.copy(
                    "COPY pg_temp.incoming FROM STDIN WITH (FORMAT CSV, ENCODING 'UTF8')"
                ) as cp,
                (stage.folder / table).open("rb") as stream,
            ):
                while data := stream.read(chunk):
                    cp.write(data)
            if write:
                cur.execute(
                    f"INSERT INTO public.{table} ({columns}) SELECT * FROM pg_temp.incoming"
                )
                require(cur.rowcount == stage.counts[table], "insert count")
            copy_seconds += perf_counter() - start
            start = perf_counter()
            # Multiset comparison includes source IDs, all mapped decimals, times and FK pointers.
            cur.execute(f"""SELECT EXISTS (SELECT * FROM pg_temp.incoming
                EXCEPT ALL SELECT {columns} FROM public.{table})""")
            require(not cur.fetchone()[0], f"persistence mismatch in {table}")
            cur.execute("DROP TABLE pg_temp.incoming")
            checks += perf_counter() - start
    stage.seconds.update(load=copy_seconds, compare=checks)


def counts(s):
    return {t: scalar(s, f"SELECT count(*) FROM public.{t}") for t in sorted(TABLES)}


def reconcile(s, stage):
    persisted = counts(s)
    for table, definition in TABLES.items():
        if "source_key" in definition.c or table in ("source_row", "issue"):
            require(persisted[table] == stage.counts[table], f"count mismatch in {table}")
    source = stage.release
    rows = s.execute(
        text("""SELECT file_name, sha256, size_bytes FROM source_file
                 WHERE import_batch_id=:b ORDER BY position"""),
        {"b": stage.batch},
    )
    require(
        [tuple(r) for r in rows]
        == [(n, source.files[n]["sha256"], source.files[n]["bytes"]) for n in sorted(source.files)],
        "persisted source fingerprints",
    )
    results = {
        "persisted": persisted,
        "database_bytes": scalar(s, "SELECT pg_database_size(current_database())"),
    }
    if source.code == "A1":
        require(
            scalar(s, "SELECT sum(item_rows) FROM receipt_observation")
            == stage.controls["raw_items"]
            and scalar(s, "SELECT count(*) FROM receipt_observation WHERE item_rows=0")
            == stage.issues["no_items"],
            "receipt coverage",
        )
    elif source.code == "A2":
        row = s.execute(
            text("""SELECT count(distinct business_date),sum(servings),
                           count(*) FILTER (WHERE servings=0) FROM daily_demand""")
        ).one()
        require(
            tuple(row) == tuple(stage.controls[k] for k in ("observed_days", "servings", "zeros")),
            "demand coverage",
        )
    else:
        results.update(operations(s, stage.controls))
    return results


def operations(s, controls):
    # New releases have no planner statistics until publication. In this whole-ledger
    # comparison, an inner rescan for every batch can be quadratic. Limit the hint
    # to these checks. A failure rolls back the transaction-local setting.
    original = scalar(s, "SHOW enable_nestloop")
    s.execute(text("SET LOCAL enable_nestloop = off"))
    result = _check_operations(s, controls)
    scalar(s, "SELECT set_config('enable_nestloop', :setting, true)", setting=original)
    return result


def _check_operations(s, controls):
    totals = controls["totals"]
    charges = s.execute(
        text("""SELECT sum(gross_amount),sum(discount_amount),sum(tax_amount),
        (SELECT coalesce(sum(amount),0) FROM refund WHERE status='posted'),
        (SELECT sum(amount) FROM expense) FROM order_line""")
    ).one()
    gross, discount, tax, refunds, expenses = charges
    require(
        [v * 100 for v in charges]
        == [totals.get(k, 0) for k in ("gross", "discount", "tax", "refunds")]
        + [controls["expenses_paise"]],
        "sales controls",
    )
    require(
        not scalar(
            s,
            """SELECT EXISTS (
        SELECT o.id FROM sales_order o LEFT JOIN order_line l ON l.order_id=o.id
        GROUP BY o.dataset_id,o.id HAVING (o.status='completed')<>(count(l.id)>0)
        OR o.gross<>coalesce(sum(l.gross_amount),0)
        OR o.discount<>coalesce(sum(l.discount_amount),0)
        OR o.tax<>coalesce(sum(l.tax_amount),0))""",
        ),
        "ticket details",
    )
    require(
        not scalar(
            s,
            """SELECT EXISTS (
        SELECT e.id FROM event e LEFT JOIN sales_order o ON o.event_id=e.id
        LEFT JOIN expense x ON x.event_id=e.id
        GROUP BY e.id,e.status HAVING count(o.id)<>(e.status='delivered')::int
            OR count(x.id)<>(e.status='delivered')::int)""",
        ),
        "event duplication",
    )
    require(
        not scalar(
            s,
            """SELECT EXISTS (
        SELECT b.id FROM prep_batch b LEFT JOIN serving v ON v.batch_id=b.id
        LEFT JOIN waste w ON w.batch_id=b.id
        WHERE b.prepared_portions IS DISTINCT FROM v.served_portions+coalesce(w.qty,0)
           OR w.cost_numerator::numeric*b.prepared_portions<>
              w.qty*b.food_cost*100000*w.cost_denominator)""",
        ),
        "prepared loss",
    )
    require(
        not scalar(
            s,
            """SELECT EXISTS (
        SELECT 1 FROM movement m LEFT JOIN waste w ON w.movement_id=m.id
        JOIN ingredient i ON i.id=m.ingredient_id JOIN unit u ON u.id=i.unit_id
        WHERE m.kind='raw' AND (w.qty IS DISTINCT FROM -m.signed_qty OR u.symbol<>w.unit))""",
        ),
        "raw loss",
    )
    require(
        not scalar(
            s,
            """SELECT EXISTS (SELECT 1 FROM (
        SELECT sum(signed_qty) OVER (PARTITION BY lot_id ORDER BY effective_at,id) AS qty
        FROM movement) q WHERE qty<0)""",
        ),
        "negative prefix",
    )
    require(
        not scalar(
            s,
            """SELECT EXISTS (
        SELECT c.policy_id FROM closing_control c JOIN stock_lot l ON l.policy_id=c.policy_id
        JOIN movement m ON m.lot_id=l.id GROUP BY c.policy_id,c.qty
        HAVING sum(m.signed_qty)<>c.qty)""",
        ),
        "closing quantity",
    )
    values = {
        k: v
        for k, v in s.execute(
            text("""SELECT kind,sum(abs(signed_qty)*unit_cost)*100000
        FROM movement m JOIN stock_lot l ON l.id=m.lot_id GROUP BY kind""")
        )
    }
    for key in ("opening", "receipt", "raw", "issue", "adjustment"):
        require(values.get(key, 0) == totals.get(key + "_value", 0), "stock value")
    closing = (
        values["opening"]
        + values.get("receipt", 0)
        - sum(values.get(k, 0) for k in ("raw", "issue", "adjustment"))
    )
    require(closing == totals["closing_value"], "closing value")
    return dict(
        inr=dict(
            gross=gross,
            discount=discount,
            tax=tax,
            refunds=refunds,
            net=gross - discount - refunds,
            expenses=expenses,
        ),
        millipaise={k: int(v) for k, v in dict(**values, closing=closing).items()},
    )

"""Command-owned bookings, line allocations, fulfilment and posted credits."""

from fractions import Fraction

from .planning import ingredients, requirement
from .postings import close
from .transaction import ensure, exact


def booking(w, b):
    ensure(b.service_date >= w.day)
    w.get("outlet", b.outlet_id)
    key = w.create(
        "event",
        outlet_id=b.outlet_id,
        booking_date=w.day,
        service_date=b.service_date,
        event_type=b.event_type,
        expected_guests=b.expected_guests,
        quote=b.quote,
        status="booked",
    )
    for dish in b.menu:
        w.create("event_menu", event_id=key, **dish.model_dump())


def release_remaining(w, key):
    for r in w.many("SELECT id FROM reservation WHERE event_id=:e AND status='active'", e=key):
        w.update("reservation", r["id"], status="released")


def change(w, b, key):
    e = w.get("event", key, True)
    ensure(e["status"] in ("booked", "confirmed"), 409)
    ensure(
        not w.scalar(
            """SELECT 1 FROM prep_batch WHERE event_id=:e
                            UNION ALL SELECT 1 FROM sales_order WHERE event_id=:e""",
            e=key,
        ),
        409,
    )
    if b.action == "amend":
        ensure(b.portions or b.expected_guests)
        if b.portions:
            menu = w.scalar(
                "SELECT id FROM event_menu WHERE event_id=:e AND dish_id=:d",
                e=key,
                d=b.portions.dish_id,
            )
            ensure(menu, 404)
            w.update("event_menu", menu, planned_portions=b.portions.planned_portions)
        if b.expected_guests:
            w.update("event", key, expected_guests=b.expected_guests)
        if e["status"] == "booked":
            return
    else:
        ensure(not b.portions and not b.expected_guests)
    release_remaining(w, key)
    if b.action == "cancel":
        w.update("event", key, decision_date=w.day, status="cancelled")
        return
    ensure(b.action == "amend" or e["status"] == "booked", 409)
    missing, parts = ingredients(w.s, dict(event_id=key, service_date=e["service_date"]))
    ensure(not missing and parts)
    for (ingredient, _, _), inputs in parts.items():
        need = requirement(inputs)
        w.create(
            "reservation",
            event_id=key,
            ingredient_id=ingredient,
            reserved_qty=exact(need, 9),
            status="active",
        )
    w.update("event", key, decision_date=w.day, status="confirmed")


def allocate(gross, discount):
    total = sum(gross)
    ensure(discount <= total)
    if not total:
        return [0] * len(gross)
    shares = [Fraction(discount) * Fraction(v) * 10**6 / Fraction(total) for v in gross]
    amounts = [int(v) for v in shares]
    residual = int(discount * 10**6) - sum(amounts)
    order = sorted(range(len(gross)), key=lambda i: amounts[i] - shares[i])
    for i in order[:residual]:
        amounts[i] += 1
    return [exact(Fraction(v, 10**6), 6) for v in amounts]


def order(w, b):
    if b.event_id:
        e = w.get("event", b.event_id, True)
        ensure(
            e["outlet_id"] == b.outlet_id
            and e["service_date"] == w.day
            and e["status"] in ("confirmed", "delivered")
        )
    gross = [line.qty * line.unit_price for line in b.lines]
    tax = sum(line.tax_amount for line in b.lines)
    shares = allocate(gross, b.discount)
    key = w.create(
        "sales_order",
        outlet_id=b.outlet_id,
        event_id=b.event_id,
        ticket_key=b.ticket_key,
        business_date=w.day,
        ordered_on=w.day,
        segment="catering" if b.event_id else "restaurant",
        status="open",
        gross=sum(gross),
        discount=b.discount,
        tax=tax,
        amount_due=sum(gross) - b.discount + tax,
    )
    for i, line in enumerate(b.lines):
        if b.event_id:
            ensure(
                w.scalar(
                    "SELECT 1 FROM event_menu WHERE event_id=:e AND dish_id=:d",
                    e=b.event_id,
                    d=line.dish_id,
                )
            )
        w.create(
            "order_line",
            outlet_id=b.outlet_id,
            order_id=key,
            line_key=str(i + 1),
            gross_amount=gross[i],
            discount_amount=shares[i],
            cost_basis="batch",
            **line.model_dump(),
        )


def serve(w, b):
    order = w.get("sales_order", b.order_id, True)
    ensure(order["status"] == "open", 409)
    event = order["event_id"]
    if event:
        e = w.get("event", event, True)
        ensure(e["status"] in ("confirmed", "delivered"))
        if e["status"] == "confirmed":
            ensure(b.actual_guests)
            release_remaining(w, event)
            w.update("event", event, status="delivered", actual_guests=b.actual_guests)
        else:
            ensure(b.actual_guests is None)
    else:
        ensure(b.actual_guests is None)
    lines = {r["id"]: r for r in w.many("SELECT * FROM order_line WHERE order_id=:k", k=b.order_id)}
    remaining = {k: r["qty"] for k, r in lines.items()}
    for a in b.allocations:
        ensure(a.line_id in lines)
        batch = w.get("prep_batch", a.batch_id, True)
        ensure(
            batch["event_id"] == event
            and batch["outlet_id"] == order["outlet_id"]
            and batch["dish_id"] == lines[a.line_id]["dish_id"]
            and not batch["closed_at"]
        )
        remaining[a.line_id] -= a.served_portions
        w.create(
            "serving",
            outlet_id=order["outlet_id"],
            dish_id=batch["dish_id"],
            served_at=w.at,
            **a.model_dump(),
        )
        close(w, batch)
    ensure(not any(remaining.values()), 409)
    w.update(
        "sales_order",
        b.order_id,
        status="completed",
        served_at=w.at,
        local_time=w.at.time(),
        billed_state="delivered" if event else None,
    )


def credit(w, b, key):
    ensure(w.get("sales_order", key, True)["status"] == "completed")
    line = w.get("order_line", b.line_id, True)
    ensure(line["order_id"] == key and b.amount > 0)
    paid = w.scalar(
        """SELECT coalesce(sum(amount),0) FROM refund
                     WHERE line_id=:line AND status='posted'""",
        line=b.line_id,
    )
    ensure(paid + b.amount <= line["gross_amount"] - line["discount_amount"], 409)
    w.create(
        "refund",
        line_id=b.line_id,
        credit_key=b.credit_key,
        posted_at=w.at,
        amount=b.amount,
        status="posted",
    )

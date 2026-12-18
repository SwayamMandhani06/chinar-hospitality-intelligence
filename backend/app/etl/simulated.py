"""B, version 1.0. All references use the validated, contiguous per-file keys."""

from datetime import timedelta, timezone
from decimal import Decimal

from scripts.hospitality.validate import Reader, require

# The scenario covers modern India only. No dependency on the host's timezone database.
IST = timezone(timedelta(hours=5, minutes=30), "Asia/Kolkata")
ORDER = """outlet unit category dish ingredient supplier customer recipe part policy event
event_menu reservation coverage orders line refund purchase lot closing batch serving
movement adjustment waste expense rejected""".split()


def instant(value):
    require(value.tzinfo is None, "unexpected offset")
    return value.replace(tzinfo=IST)


def paise(n):
    return Decimal(n).scaleb(-2)


def rate(n):
    return Decimal(n).scaleb(-5)


def transform(stage):
    source = stage.release
    db = Reader(source.root, source.meta)
    # Only bounded parent keys are indexed. Never retain the movement stream.
    recipes = {}
    policies = {}
    orders = {}
    lots = {}
    batches = {}
    expenses = 0
    for table in ORDER:
        for r in db.rows(table):
            k = r.id
            row = stage.coordinate(table + ".csv", k + 1, k, tuple(r))

            def put(target, pk=k, origin=row, **fields):
                stage.fact(target, pk, origin, pk, **fields)

            match table:
                case "outlet":
                    put(table, name=r.name, timezone=source.meta["timezone"])
                case "unit":
                    put(table, symbol=r.symbol)
                case "category":
                    put(table, name=r.name)
                case "dish":
                    put(
                        table,
                        name=r.name,
                        category_id=r.category,
                        unit_price=paise(r.unit_price),
                        serving_unit="portion",
                    )
                case "ingredient":
                    put(table, name=r.name, unit_id=r.unit, material_kind="food")
                case "supplier":
                    put(table, code=r.code)
                case "customer":
                    put(table, pseudonym=r.alias)
                case "recipe":
                    recipes[k] = r.dish
                    put(table, dish_id=r.dish, valid_from=r.valid_from, yield_portions=r.yield_qty)
                case "part":
                    put(
                        "recipe_part",
                        recipe_id=r.recipe,
                        ingredient_id=r.ingredient,
                        unit_id=r.unit,
                        input_qty=r.qty,
                    )
                case "policy":
                    policies[k] = dict(
                        outlet_id=r.outlet, ingredient_id=r.ingredient, supplier_id=r.supplier
                    )
                    put(
                        "stock_policy",
                        **policies[k],
                        pack_qty=r.pack,
                        safety_qty=r.safety,
                        lead_days=r.lead_days,
                        valid_from=db.start,
                    )
                case "event":
                    put(
                        table,
                        outlet_id=r.outlet,
                        customer_id=r.customer,
                        booking_date=r.booked,
                        service_date=r.service,
                        decision_date=r.decided,
                        event_type=r.kind,
                        expected_guests=r.expected,
                        actual_guests=r.actual,
                        status=r.status,
                        quote=paise(r.quote),
                    )
                case "event_menu":
                    put(table, event_id=r.event, dish_id=r.dish, planned_portions=r.portions)
                case "reservation":
                    put(
                        table,
                        event_id=r.event,
                        ingredient_id=r.ingredient,
                        reserved_qty=r.qty,
                        status=r.status,
                    )
                case "coverage":
                    put(
                        table,
                        outlet_id=r.outlet,
                        business_date=r.day,
                        state=r.state,
                        promotion=r.promotion,
                        family="service",
                        segment="all",
                        evidence="coverage.csv",
                    )
                case "orders":
                    orders[k] = r.outlet
                    completed = r.status == "completed"
                    put(
                        "sales_order",
                        ticket_key=str(k),
                        outlet_id=r.outlet,
                        customer_id=r.customer,
                        event_id=r.event,
                        business_date=r.at.date(),
                        ordered_on=r.at.date(),
                        local_time=r.at.time(),
                        served_at=instant(r.at) if completed else None,
                        segment="catering" if r.event else "restaurant",
                        channel=r.channel,
                        billed_state="delivered" if r.event and completed else None,
                        status=r.status,
                        gross=paise(r.gross),
                        discount=paise(r.discount),
                        tax=paise(r.tax),
                        amount_due=paise(r.amount_due),
                    )
                case "line":
                    put(
                        "order_line",
                        line_key=str(k),
                        order_id=r.orders,
                        dish_id=r.dish,
                        outlet_id=orders[r.orders],
                        qty=r.qty,
                        unit_price=paise(r.price),
                        gross_amount=paise(r.gross),
                        discount_amount=paise(r.discount),
                        tax_amount=paise(r.tax),
                        cost_basis="batch",
                    )
                case "refund":
                    put(
                        table,
                        line_id=r.line,
                        credit_key=str(k),
                        posted_at=instant(r.posted),
                        amount=paise(r.amount),
                        status=r.status,
                    )
                case "purchase":
                    p = policies[r.policy]
                    put(
                        table,
                        outlet_id=p["outlet_id"],
                        supplier_id=p["supplier_id"],
                        ordered_on=r.ordered,
                        due_on=r.due,
                        status="received",
                    )
                    put(
                        "purchase_line",
                        purchase_id=k,
                        line_no=1,
                        policy_id=r.policy,
                        **p,
                        ordered_qty=r.qty,
                        agreed_cost=rate(r.cost),
                    )
                case "lot":
                    lots[k] = p = policies[r.policy]
                    put(
                        "stock_lot",
                        policy_id=r.policy,
                        **p,
                        purchase_line_id=r.purchase,
                        received_on=r.received.date(),
                        received_at=instant(r.received),
                        expiry_date=r.expiry,
                        qty=r.qty,
                        unit_cost=rate(r.cost),
                    )
                case "closing":
                    put("closing_control", policy_id=r.policy, qty=r.qty, as_of=db.end)
                case "batch":
                    dish = recipes[r.recipe]
                    t = instant(r.at)
                    batches[k] = (dish, r.outlet, t)
                    put(
                        "prep_batch",
                        recipe_id=r.recipe,
                        dish_id=dish,
                        outlet_id=r.outlet,
                        event_id=r.event,
                        completed_at=t,
                        closed_at=t,
                        prepared_portions=r.prepared,
                        food_cost=rate(r.cost),
                    )
                case "serving":
                    dish, outlet, t = batches[r.batch]
                    put(
                        table,
                        batch_id=r.batch,
                        line_id=r.line,
                        outlet_id=outlet,
                        dish_id=dish,
                        served_at=t,
                        served_portions=r.qty,
                    )
                case "movement":
                    p = lots[r.lot]
                    put(
                        table,
                        lot_id=r.lot,
                        outlet_id=p["outlet_id"],
                        ingredient_id=p["ingredient_id"],
                        effective_at=instant(r.at),
                        kind=r.kind,
                        signed_qty=r.signed,
                        batch_id=r.batch,
                    )
                case "adjustment":
                    put(table, movement_id=r.movement, movement_kind="adjustment", reason=r.reason)
                case "waste":
                    put(
                        table,
                        occurred_at=instant(r.at),
                        movement_id=r.movement,
                        movement_kind="raw" if r.movement else None,
                        batch_id=r.batch,
                        qty=r.qty,
                        unit=r.unit,
                        reason=r.reason,
                        cost_numerator=r.cost_numerator,
                        cost_denominator=r.cost_denominator,
                    )
                case "expense":
                    expenses += r.amount
                    put(
                        table,
                        outlet_id=r.outlet,
                        event_id=r.event,
                        incurred_on=r.day,
                        kind=r.kind,
                        amount=paise(r.amount),
                    )
                case "rejected":
                    put(
                        table,
                        outlet_id=r.outlet,
                        dish_id=r.dish,
                        requested_at=instant(r.at),
                        qty=r.qty,
                        reason=r.reason,
                    )
    require(db.done == db.limits.keys() and not db.mismatches, "changed simulated input")
    stage.controls["expenses_paise"] = expenses

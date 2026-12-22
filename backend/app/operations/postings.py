"""Inventory commands, conservation and exact valuation of production and disposal."""

from fractions import Fraction

from . import commands as forms
from .transaction import ensure, exact


def fields(body):
    return body.model_dump(exclude={"expected_revision", "business_date"})


def ingredient(w, b):
    w.get("unit", b.unit_id)
    ensure(not w.scalar("SELECT 1 FROM ingredient WHERE lower(name)=lower(:n)", n=b.name), 409)
    w.create("ingredient", material_kind="food", **fields(b))


def supplier(w, b):
    w.create("supplier", code=b.code)


def recipe(w, b):
    w.get("dish", b.dish_id)
    ensure(
        not w.scalar(
            """SELECT 1 FROM recipe WHERE dish_id=:dish
        AND (valid_to IS NULL OR valid_to>:day)""",
            dish=b.dish_id,
            day=w.day,
        ),
        409,
    )
    key = w.create("recipe", dish_id=b.dish_id, valid_from=w.day, yield_portions=b.yield_portions)
    for part in b.parts:
        ensure(w.get("ingredient", part.ingredient_id)["unit_id"] == part.unit_id)
        w.create("recipe_part", recipe_id=key, **part.model_dump())


def policy(w, b):
    w.get("ingredient", b.ingredient_id)
    w.get("supplier", b.supplier_id)
    w.get("outlet", b.outlet_id)
    w.create("stock_policy", valid_from=w.day, **fields(b))


def purchase(w, b):
    p = w.get("stock_policy", b.policy_id)
    ensure(b.due_on >= w.day and p["valid_from"] <= w.day)
    ensure(
        not w.scalar(
            """SELECT 1 FROM stock_policy WHERE outlet_id=:outlet AND
        ingredient_id=:ingredient AND valid_from>:since AND valid_from<=:day""",
            outlet=p["outlet_id"],
            ingredient=p["ingredient_id"],
            since=p["valid_from"],
            day=w.day,
        )
    )
    key = w.create(
        "purchase",
        outlet_id=p["outlet_id"],
        supplier_id=p["supplier_id"],
        ordered_on=w.day,
        due_on=b.due_on,
        status="ordered",
    )
    w.create(
        "purchase_line",
        purchase_id=key,
        line_no=1,
        policy_id=b.policy_id,
        outlet_id=p["outlet_id"],
        ingredient_id=p["ingredient_id"],
        supplier_id=p["supplier_id"],
        ordered_qty=b.ordered_qty,
        agreed_cost=b.agreed_cost,
    )


def movement(w, lot, kind, qty, batch=None):
    return w.create(
        "movement",
        lot_id=lot["id"],
        outlet_id=lot["outlet_id"],
        ingredient_id=lot["ingredient_id"],
        effective_at=w.at,
        kind=kind,
        signed_qty=qty,
        batch_id=batch,
    )


def receipt(w, b):
    line = w.get("purchase_line", b.purchase_line_id, True)
    order = w.get("purchase", line["purchase_id"], True)
    ensure(order["status"] in ("ordered", "partial") and b.expiry_date > w.day)
    received = w.scalar(
        "SELECT coalesce(sum(qty),0) FROM stock_lot WHERE purchase_line_id=:k", k=b.purchase_line_id
    )
    total = received + b.qty
    ensure(total <= line["ordered_qty"], 409)
    lot = w.create(
        "stock_lot",
        **{k: line[k] for k in ("policy_id", "ingredient_id", "supplier_id", "outlet_id")},
        received_on=w.day,
        received_at=w.at,
        **fields(b),
    )
    movement(w, w.get("stock_lot", lot), "receipt", b.qty)
    w.update(
        "purchase", order["id"], status="received" if total == line["ordered_qty"] else "partial"
    )


def adjustment(w, b):
    lot = w.get("stock_lot", b.lot_id)
    posting = movement(w, lot, "adjustment", -b.qty)
    w.create("adjustment", movement_id=posting, movement_kind="adjustment", reason=b.reason)


def consume_reservations(w, event, amounts):
    active = w.many("SELECT * FROM reservation WHERE event_id=:e AND status='active'", e=event)
    for r in active:
        used = amounts.get(r["ingredient_id"], 0)
        if not used:
            continue
        w.update("reservation", r["id"], status="consumed")
        if r["reserved_qty"] > used:
            w.create(
                "reservation",
                event_id=event,
                ingredient_id=r["ingredient_id"],
                reserved_qty=r["reserved_qty"] - used,
                status="active",
            )


def preparation(w, b):
    recipe = w.get("recipe", b.recipe_id)
    ensure(recipe["valid_from"] <= w.day and (not recipe["valid_to"] or recipe["valid_to"] > w.day))
    if b.event_id:
        event = w.get("event", b.event_id, True)
        ensure(
            event["status"] == "confirmed"
            and event["service_date"] == w.day
            and event["outlet_id"] == b.outlet_id
        )
        ensure(
            w.scalar(
                "SELECT 1 FROM event_menu WHERE event_id=:e AND dish_id=:d",
                e=b.event_id,
                d=recipe["dish_id"],
            )
        )
    parts = w.many("SELECT * FROM recipe_part WHERE recipe_id=:recipe", recipe=b.recipe_id)
    ensure(parts)
    needs = {
        r["ingredient_id"]: exact(
            Fraction(r["input_qty"]) * b.prepared_portions / recipe["yield_portions"], 9
        )
        for r in parts
    }
    lots = w.many(
        """SELECT l.id,l.outlet_id,l.ingredient_id,l.unit_cost,sum(m.signed_qty) AS qty
        FROM stock_lot l JOIN movement m ON m.lot_id=l.id WHERE l.outlet_id=:outlet
        AND l.expiry_date>:day AND l.ingredient_id IN
            (SELECT ingredient_id FROM recipe_part WHERE recipe_id=:recipe)
        GROUP BY l.dataset_id,l.id HAVING sum(m.signed_qty)>0
        ORDER BY l.expiry_date,l.received_at,l.id""",
        outlet=b.outlet_id,
        day=w.day,
        recipe=b.recipe_id,
    )
    uses = []
    cost = Fraction()
    left = needs.copy()
    for lot in lots:
        ingredient = lot["ingredient_id"]
        take = min(left[ingredient], lot["qty"])
        if take:
            ensure(lot["unit_cost"] is not None)
            uses.append((lot, take))
            cost += Fraction(take) * Fraction(lot["unit_cost"])
            left[ingredient] -= take
    ensure(not any(left.values()), 409)
    key = w.create(
        "prep_batch",
        completed_at=w.at,
        dish_id=recipe["dish_id"],
        food_cost=exact(cost, 6),
        **fields(b),
    )
    for lot, take in uses:
        movement(w, lot, "issue", -take, key)
    if b.event_id:
        consume_reservations(w, b.event_id, needs)


def close(w, batch):
    left = batch["prepared_portions"] - w.scalar(
        """SELECT
        (SELECT coalesce(sum(served_portions),0) FROM serving WHERE batch_id=:k)
        +(SELECT coalesce(sum(qty),0) FROM waste WHERE batch_id=:k)""",
        k=batch["id"],
    )
    ensure(left >= 0, 409)
    if not left:
        w.update("prep_batch", batch["id"], closed_at=w.at)


def waste(w, b):
    if isinstance(b, forms.Raw):
        lot = w.get("stock_lot", b.lot_id)
        ensure(lot["unit_cost"] is not None)
        unit = w.scalar(
            """SELECT symbol FROM unit JOIN ingredient i ON i.unit_id=unit.id
                         WHERE i.id=:k""",
            k=lot["ingredient_id"],
        )
        origin = dict(movement_id=movement(w, lot, "raw", -b.qty), movement_kind="raw", unit=unit)
        cost = Fraction(lot["unit_cost"]) * Fraction(b.qty)
    else:
        batch = w.get("prep_batch", b.batch_id, True)
        ensure(batch["closed_at"] is None and batch["food_cost"] is not None, 409)
        cost = Fraction(batch["food_cost"]) * b.qty / batch["prepared_portions"]
        origin = dict(batch_id=b.batch_id, unit="portion")
    scaled = cost * 100000
    ensure(max(scaled.numerator, scaled.denominator) < 2**63)
    w.create(
        "waste",
        occurred_at=w.at,
        qty=b.qty,
        reason=b.reason,
        cost_numerator=scaled.numerator,
        cost_denominator=scaled.denominator,
        **origin,
    )
    if isinstance(b, forms.Prepared):
        close(w, batch)


def expense(w, b):
    ensure(b.amount > 0 and (b.event_id is not None) == (b.kind in ("transport", "other_direct")))
    if b.event_id:
        ensure(w.get("event", b.event_id, True)["outlet_id"] == b.outlet_id)
    w.create("expense", incurred_on=w.day, **fields(b))


def customer(w, b):
    exists = w.scalar("SELECT 1 FROM customer WHERE lower(pseudonym)=lower(:p)", p=b.pseudonym)
    ensure(not exists, 409)
    w.create("customer", pseudonym=b.pseudonym)


def dish_create(w, b):
    w.get("category", b.category_id)
    ensure(not w.scalar("SELECT 1 FROM dish WHERE lower(name)=lower(:n)", n=b.name), 409)
    dish_id = w.create(
        "dish",
        name=b.name,
        category_id=b.category_id,
        serving_unit="portion",
        unit_price=b.unit_price,
    )
    recipe_id = w.create(
        "recipe", dish_id=dish_id, valid_from=w.day, yield_portions=b.yield_portions
    )
    for part in b.parts:
        ensure(w.get("ingredient", part.ingredient_id)["unit_id"] == part.unit_id)
        w.create("recipe_part", recipe_id=recipe_id, **part.model_dump())


def dish_update(w, b, key):
    ensure(w.scope != "B-work-a8c70231b2443961", 403)
    w.get("dish", key)
    changes = {}
    if b.name is not None:
        ensure(
            not w.scalar(
                "SELECT 1 FROM dish WHERE lower(name)=lower(:n) AND id<>:id", n=b.name, id=key
            ),
            409,
        )
        changes["name"] = b.name
    if b.category_id is not None:
        w.get("category", b.category_id)
        changes["category_id"] = b.category_id
    if b.unit_price is not None:
        changes["unit_price"] = b.unit_price
    ensure(changes)
    w.update("dish", key, **changes)

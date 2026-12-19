"""KPI arithmetic stays rational until final decimal serialization."""

from decimal import Decimal, localcontext
from fractions import Fraction

from .schemas import Measure


def display(value):
    if value is None:
        return None
    number = Fraction(value)
    with localcontext() as ctx:
        ctx.prec = 48
        return (Decimal(number.numerator) / number.denominator).quantize(Decimal("0.000001"))


def ratio(numerator, denominator, factor=100):
    if numerator is None or denominator is None or denominator <= 0:
        return None
    return factor * Fraction(numerator) / Fraction(denominator)


def subtract(value, *deductions):
    if value is None or None in deductions:
        return None
    return Fraction(value) - sum(map(Fraction, deductions))


def measure(key, value, unit, evidence, reason=None, *, observed=False):
    if value is None and not reason:
        raise ValueError(f"Missing reason for {key}")
    return Measure(
        id=key,
        value=display(value),
        unit=unit,
        evidence=int(evidence),
        status="unavailable" if value is None else "observed" if observed else "simulated",
        reason=reason if value is None else None,
    )


def financial(row, *, whole=True, operating=True, failure=None, currency="INR", expense_only=False):
    """Return unrounded values for ranking and typed measures for transport."""
    numbers = {}
    items = []
    orders = row.get("orders", 0)
    lines = row.get("lines", 0)
    entries = row.get("entries", 0)
    money_error = failure or ("UNKNOWN_CURRENCY" if currency != "INR" else None)

    def put(key, value, unit="INR", reason=None, count=lines):
        error = failure or (money_error if unit.startswith("INR") else None) or reason
        numbers[key] = None if error else value
        items.append(measure(key, numbers[key], unit, count, error or "MISSING_INPUT"))
        return numbers[key]

    def rate(key, top, bottom, unit="%", factor=100, reason=None):
        unavailable = reason or (money_error if key != "items_per_order" else None)
        if not unavailable:
            if top is None or bottom is None:
                unavailable = "MISSING_INPUT"
            elif bottom <= 0:
                unavailable = "ZERO_DENOMINATOR" if bottom == 0 else "NEGATIVE_DENOMINATOR"
        put(key, ratio(top, bottom, factor), unit, unavailable, orders)

    split = None if operating else "UNATTRIBUTED_EXPENSE"
    expenses = put("K33", row.get("expenses", 0), reason=split, count=entries)
    put("common_expenses", row.get("common") or 0, reason=split, count=entries)
    if expense_only:
        return numbers, items
    gross = put(
        "K01", row.get("gross", 0), reason=None if row.get("priced", True) else "MISSING_PRICE"
    )
    discount = put(
        "K30.discount",
        row.get("discount", 0),
        reason=None if row.get("allocated", True) else "MISSING_ALLOCATION",
    )
    put("tax", row.get("tax", 0), reason=None if row.get("taxed", True) else "MISSING_TAX")
    consideration = subtract(gross, discount)
    credit = put(
        "K30.refund",
        row.get("refund", 0),
        reason="MISSING_CONSIDERATION" if consideration is None else None,
    )
    revenue = put("K02", subtract(consideration, credit))
    put("K03", revenue)
    put("K04" if whole else "qualifying_orders", orders, "orders", count=orders)
    qty = put("K29", row.get("quantity", 0), "portions")
    rate("K05", revenue, orders, "INR/order", 1, None if whole else "PRODUCT_FILTER")
    rate("effective_discount_pct", discount, gross)
    rate("refund_value_pct", credit, consideration)
    if whole:
        rate("items_per_order", qty, orders, "portions/order", 1)
        discounted = put(
            "discounted_orders",
            row.get("discounted", 0),
            "orders",
            None if discount is not None else "MISSING_ALLOCATION",
            orders,
        )
        refunded = put(
            "refunded_orders",
            row.get("refunded", 0),
            "orders",
            None if credit is not None else "MISSING_CREDIT",
            orders,
        )
        full = row.get("full_refunds", 0)
        for key, count in (
            ("full_refunds", full),
            ("partial_refunds", row.get("refunded", 0) - full),
        ):
            put(key, count, "orders", None if refunded is not None else "MISSING_CREDIT", orders)
        rate("discount_frequency_pct", discounted, orders)
        rate("refund_frequency_pct", refunded, orders)
        rate("average_discount", discount, discounted, "INR/order", 1)
    cost = row.get("cogs", 0 if not lines else None)
    food = put("K07", cost, reason="MISSING_COST" if cost is None else None)
    profit = put("K08", subtract(revenue, food))
    if not whole:
        put("K27", profit)
    rate("K09", profit, revenue)
    rate("K11", food, revenue)
    loss = put("K13", row.get("loss", 0), reason=split, count=row.get("loss_count", 0))
    shrink = put(
        "shrinkage", row.get("shrinkage", 0), reason=split, count=row.get("shrinkage_count", 0)
    )
    operating_profit = put("K10", subtract(profit, expenses, loss, shrink), reason=split)
    rate("operating_margin_pct", operating_profit, revenue, reason=split)
    return numbers, items


def contribution(key, amount, base, count):
    reason = "MISSING_INPUT" if None in (amount, base) else "NONPOSITIVE_BASE"
    return measure(key + "_share_pct", ratio(amount, base), "%", count, reason)

"""Small hand controls, capability validation and OpenAPI regression."""

from datetime import date, timedelta
from decimal import Decimal as D
from fractions import Fraction
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import ValidationError
from test_resources import AUTH, BASE, URL, build

from app.etl.source import WORK_SCOPE, catalogue
from app.operations import catering, commands, inventory, planning, waste
from app.operations import schemas as sc
from app.operations.common import bucket_days, check_scope, quantity
from app.operations.fulfilment import allocate
from app.operations.replenishment import advise
from app.operations.transaction import exact
from app.resources import describe

DAY = date(2024, 1, 28)
POLICY = dict(lead_days=2, review_days=1, pack_qty=5, safety_qty=3, due=2)


def stock(**changes):
    data = dict(
        outlet_id=1,
        ingredient_id=1,
        name="Rice",
        unit="g",
        opening=40,
        intake=0,
        receipts=20,
        restaurant=28,
        catering=18,
        raw=2,
        adjustments=-9,
        closing=3,
        integral=60,
        issue_value=20,
        value=6,
        ids=[1],
        dates=[DAY + timedelta(days=5)],
        quantities=[3],
    )
    return inventory.balance(data | changes, DAY, 3)


def test_position_pack_rounding_and_idle_day_value():
    s = stock()
    assert s.average_value == 20 and s.turnover == 1
    a = advise(s, POLICY, DAY, True, 1, None)
    assert a.position == 4 and a.low and a.threshold == 5 and a.target == 6
    assert a.days_remaining == 3 and a.packs == 1 and a.suggested == 5
    assert advise(s, POLICY | dict(due=4), DAY, True, 1, None).packs == 0
    assert advise(s, POLICY | dict(lead_days=0), DAY, True, 2, None).low


@pytest.mark.parametrize("missing", ["lead_days", "safety_qty", "review_days", "pack_qty", "due"])
def test_missing_reorder_component(missing):
    a = advise(stock(), POLICY | {missing: None}, DAY, True, 0, None)
    assert a.reasons and a.suggested is None
    if missing == "review_days":
        assert a.threshold == 5 and advise(stock(), POLICY, DAY, True, 0, 2).review_source == "user"


def test_unknown_negative_expired_and_zero():
    s = stock(value=None, issue_value=None, integral=None, dates=[None])
    assert s.turnover is None and s.usable is None and "MISSING_LOT_COST" in s.reasons
    s = stock(quantities=[-1], closing=-1)
    assert s.closing == -1 and "NEGATIVE_LOT" in s.reasons and s.usable is None
    s = stock(dates=[DAY])
    assert s.closing == 3 and s.usable == 0
    assert advise(s, POLICY, DAY, True, 0, None).days_remaining == 0
    assert advise(stock(restaurant=0), POLICY, DAY, True, 0, None).days_remaining is None
    assert advise(stock(), POLICY, DAY, False, 0, None).threshold is None
    assert stock(integral=0).turnover is None


def test_decimal_and_discount_residual():
    assert quantity(Fraction(1, 3)) == D("0.333333333")
    assert exact(Fraction(1, 10**9), 9) == D("0.000000001")
    with pytest.raises(HTTPException):
        exact(Fraction(1, 3), 9)
    assert allocate([D(1)] * 3, D("0.01")) == [D(".003334"), D(".003333"), D(".003333")]
    with pytest.raises(HTTPException):
        allocate([D(1)], D(2))
    with pytest.raises(ValidationError):
        commands.Adjustment(
            business_date=DAY, expected_revision=1, lot_id=1, qty="0.0000000001", reason="shrinkage"
        )


def test_service_states_and_no_future_decision():
    e = dict(
        booking_date=date(2024, 1, 10),
        decision_date=date(2024, 1, 18),
        service_date=date(2024, 1, 20),
        status="delivered",
    )
    assert [catering.state(e, date(2024, 1, d)) for d in (9, 10, 18, 20)] == [
        None,
        "booked",
        "confirmed",
        "delivered",
    ]
    assert catering.state(e | dict(status="cancelled"), date(2024, 1, 18)) == "cancelled"


def test_event_aggregation_and_zero_divisors():
    a = dict(
        actual=2,
        expected=3,
        revenue=100,
        served=45,
        lost=5,
        expenses=10,
        bills=2,
        refunds=5,
        discount=10,
    )
    result = catering.summary([a, a | dict(actual=3, revenue=20)])
    assert result.margin_pct == 0 and result.revenue_per_guest == 24 and result.variance == -1
    zero = catering.summary([a | dict(actual=0, revenue=0)])
    assert zero.contribution == -60 and zero.margin_pct is None and zero.cost_per_guest is None
    assert catering.summary([a | dict(lost=None)]).contribution is None
    assert catering.summary([a | dict(actual=None)]).revenue_per_guest is None


def test_recipe_yield_mismatch_and_overlap():
    part = dict(
        ingredient_id=1,
        name="Rice",
        unit="g",
        input_qty=7,
        dish_id=5,
        recipe_id=1,
        yield_portions=2,
        planned_portions=3,
    )
    missing, needs = planning.parts([part])
    k = next(iter(needs))
    row = planning.compare(1, k, needs[k], stock(), 1, DAY, missing)
    assert row.required == D("10.5") and row.shortage == D("8.5")
    for records in (
        [part | dict(unit=None)],
        [part, part | dict(recipe_id=2)],
        [part | dict(yield_portions=None)],
    ):
        assert planning.parts(records) == ([5], {})
    assert planning.compare(1, k, needs[k], stock(), 1, DAY, [9]).required is None


def test_waste_fraction_rates_and_review():
    r = dict(
        period=DAY,
        outlet_id=1,
        stage="prepared",
        ingredient_id=None,
        dish_id=1,
        segment="catering",
        unit="portion",
        reason="surplus",
        qty=1,
        n=1,
        divisor=3,
        amount=100000,
        known=True,
    )
    now = waste.losses([r, r])
    assert now[0]["cost"] == Fraction(2, 3) and now[0]["incidents"] == 2
    prior = waste.losses([r])
    assert waste.recurring(now, prior)[0][0].incidents == 2
    assert not waste.recurring(now, [])[0] and not waste.recurring(now, now)[0]
    assert waste.losses([r, r | dict(known=False, amount=None)])[0]["cost"] is None
    cohort = r | dict(discarded=1, denominator=4)
    assert waste.rate(cohort, "prepared").pct == 25
    assert waste.rate(cohort | dict(closed=False), "prepared").pct is None
    assert waste.rate(cohort | dict(denominator=0), "prepared").pct is None


@pytest.mark.parametrize("code", ["A1", "A2"])
def test_public_source_restrictions(code):
    with pytest.raises(HTTPException) as exc:
        check_scope(None, describe(catalogue(code), 1), sc.StockQuery())
    assert exc.value.status_code == 422


def test_clipped_calendar():
    q = sc.FlowQuery(start="2024-02-28", end="2024-03-03", grain="month")
    assert bucket_days(q, date(2024, 2, 1)) == 2 and bucket_days(q, date(2024, 3, 1)) == 2


@pytest.mark.parametrize(
    ("path", "params"),
    [
        ("inventory", dict(segment="catering")),
        ("inventory", dict(ingredient_id=-1)),
        ("inventory/reorder", dict(review_days=-2)),
        ("inventory/movements", dict(kind="transfer")),
        ("events", dict(start=DAY, end=DAY)),
        ("events/1/plan", {}),
        ("waste/analysis", dict(start="2024-01-01", end=DAY, stage="prepared", ingredient_id=1)),
    ],
)
def test_bad_operational_filters(path, params):
    with TestClient(build(MagicMock()), headers=AUTH) as client:
        response = client.get(URL + "/" + path, params=params)
        assert response.status_code == 422 and "traceback" not in response.text.lower()


def test_command_authentication_and_openapi():
    with TestClient(build(MagicMock())) as client:
        opts = dict(
            json=dict(code="Sample", expected_revision=1, business_date=str(DAY)),
            headers={"Idempotency-Key": "unique-test-key-01"},
        )
        assert client.post(URL + "/suppliers", **opts).status_code == 401
        client.headers.update(AUTH)
        assert client.post(URL + "/suppliers", **opts).status_code == 403
        assert client.post(BASE + "/" + WORK_SCOPE + "/suppliers", **opts).status_code == 404
        definitions = [
            op
            for methods in client.app.openapi()["paths"].values()
            for op in methods.values()
            if op.get("tags", [""])[0] in ("Writable simulation", "Operational intelligence")
        ]
        assert len(definitions) == 28 and all(
            op["security"] and "409" in op["responses"] for op in definitions
        )


def test_inventory_uses_scoped_keys_for_reversals_and_lots():
    session = MagicMock()
    q = sc.StockQuery(outlet_id=1, ingredient_id=2)
    inventory.balances(session, q, DAY, DAY)
    sql = " ".join(str(session.execute.call_args.args[0]).split())
    assert "by_pos AS MATERIALIZED (" in sql
    assert "per_lot AS (" in sql
    assert "FROM win_mov GROUP BY dataset_id,lot_id" in sql
    assert "orig.dataset_id=m.dataset_id AND orig.id=m.reversal_of" in sql
    assert "b.dataset_id=m.dataset_id AND b.id=coalesce(m.batch_id,orig.batch_id)" in sql
    assert "CASE WHEN m.reversal_of IS NULL THEN m.kind" in sql
    assert "l.dataset_id=t.dataset_id AND l.id=t.lot_id" in sql
    assert "m.outlet_id=:outlet_id AND m.ingredient_id=:ingredient_id" in sql


def test_workspace_plan_rejects_repeated_aggregation():
    from scripts.verify_operations import check_lot_plan

    lot = {"Subplan Name": "CTE per_lot", "Plan Rows": 1, "Actual Rows": 3, "Actual Loops": 1}
    plan = {"Execution Time": 0, "Plan": {"Plans": [{"Plans": [lot]}]}}
    check_lot_plan(plan)
    lot["Actual Loops"] = 3
    with pytest.raises(AssertionError, match="Repeated lot aggregation"):
        check_lot_plan(plan)


def test_raw_rates_skip_batch_and_full_ledger_joins():
    session = MagicMock()
    q = sc.LossQuery(start=DAY, end=DAY + timedelta(days=1), ingredient_id=2)
    waste.raw_rates(session, q)
    sql = " ".join(str(session.execute.call_args.args[0]).split())
    assert "prep_batch" not in sql and "JOIN movement" not in sql
    assert "CASE WHEN m.reversal_of IS NULL THEN m.kind" in sql
    assert "SELECT orig.kind FROM movement orig WHERE orig.dataset_id=m.dataset_id" in sql
    assert "orig.id=m.reversal_of" in sql and "basis IN ('raw','issue')" in sql
    assert "m.ingredient_id=:ingredient_id" in sql


@pytest.mark.parametrize("grain", ["total", "week"])
def test_raw_rates_reduce_signed_postings_before_dimension_joins(grain):
    session = MagicMock()
    waste.raw_rates(session, sc.LossQuery(start=DAY, end=DAY + timedelta(days=1), grain=grain))
    sql = " ".join(str(session.execute.call_args.args[0]).split())
    assert "raw_totals AS MATERIALIZED" in sql
    assert "effective_at >= (CAST(:start AS timestamp) AT TIME ZONE 'Asia/Kolkata')" in sql
    assert "kind IN ('raw','issue','reversal')" in sql
    assert sql.index("sum(qty) AS net") < sql.index("FROM raw_totals j JOIN ingredient")
    assert "GROUP BY 1,2,3,4,5" in sql
    assert "-sum(net) AS denominator" in sql
    assert ("date_trunc('week'," in sql) == (grain == "week")

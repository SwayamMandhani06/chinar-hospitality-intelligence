from datetime import date
from decimal import Decimal
from math import sqrt
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from test_resources import URL, build

from app.etl.source import catalogue
from app.forecast.evaluation import compare, evaluate, scale, scores, select, split
from app.forecast.extract import extract, supported
from app.forecast.models import BASE, features, fit
from app.forecast.registry import forecast_value
from app.forecast.series import DAY, History, Point, Scope, Unavailable, calendar, profile
from app.forecast.supply import convert, suggest

START = date(2024, 1, 1)


def observations(n=140):
    return [Point(day=START + DAY * i, value=(i % 7 + 1) * 2, state="observed") for i in range(n)]


def test_gap_zero_closure_and_week():
    points = observations(14)
    points[0] = Point(day=START, value=0, state="closed")
    points[1].value = 0
    points.pop(3)
    daily = calendar(START, START + 13 * DAY, points, False)
    assert daily[3].value is None and daily[1].value == 0 and daily[1].state == "observed"
    assert profile(daily, "day")["zeros"] == 2
    assert profile(daily, "day")["closed"] == 1
    weeks = calendar(START, START + 13 * DAY, points, True)
    assert [p.value for p in weeks] == [None, 56]
    with pytest.raises(Unavailable):
        calendar(START, START + 13 * DAY, points + points[:1], False)


def test_weekly_cut_and_minimum():
    q = Scope(grain="week", outlet_id=1)
    weeks = calendar(START, START + 294 * DAY, observations(295), True)
    assert split(weeks, q) == ([26, 30, 34, 38], False)
    assert weeks[-1].day.weekday() == 6
    with pytest.raises(Unavailable):
        split(weeks[1:], q)
    weeks[-1].value = None
    with pytest.raises(Unavailable):
        split(weeks, q)


def test_chronology():
    p = observations()
    q = Scope(outlet_id=1)
    cuts, _ = split(p, q)
    assert cuts == [112, 119, 126, 133]
    assert all(p[c - 1].day < p[c].day for c in cuts)
    with pytest.raises(Unavailable):
        split(p[:28], q)
    with pytest.raises(Unavailable):
        split(p[:100] + p[101:], q)
    with pytest.raises(ValueError):
        History(outlet_id=1, start=START, end=START)


def test_features_and_baselines():
    data = observations()
    for i, p in enumerate(data):
        p.value = i + 1
    vector = features(list(range(1, 15)), START, 7)
    assert vector[:4] == [14, 8, 11, 2]
    assert vector[4:] == [0, 1, 1]
    assert fit("last", data, "day")[0](3) == [140] * 3
    assert fit("mean", data, "day")[0](2) == [70.5] * 2
    assert fit("moving", data, "day")[0](3) == [137] * 3
    assert fit("seasonal", data, "day")[0](8) == [134, 135, 136, 137, 138, 139, 140, 134]
    assert fit("moving", data, "week")[0](4) == [138.5] * 4
    with pytest.raises(Unavailable):
        features([1, None], START, 2)


def test_metrics_and_zero_denominators():
    m = scores([0, 4, 8], [2, 3, 5], [2] * 3)
    assert m["mae"] == 2 and m["rmse"] == pytest.approx(sqrt(14 / 3))
    assert m["wape"] == 50 and m["bias"] == pytest.approx(2 / 3) and m["mase"] == 1
    assert scores([0], [2], [None])["wape"] is None
    assert scores([4], [4], [0])["mase"] is None
    assert scale(observations(), 7) == 0
    with pytest.raises(Unavailable):
        scores([], [], [])


def test_sparse_and_fallback():
    points = observations()
    for p in points:
        p.value = 0
    q = Scope(outlet_id=1, dish_id=1)
    r, values = evaluate(points, q)
    assert r["sparse"] and values == [0] * 7 and r["selected"] == "last"
    assert r["test"]["last"]["scores"]["wape"] is None
    results = compare(points, q, [100], ("bad", "last"))
    assert results["bad"]["failure"] and select(results) == "last"


def test_future_mutation():
    points = observations()
    q = Scope(outlet_id=1)
    origins, _ = split(points, q)
    before = compare(points, q, origins[:-1], BASE)
    for p in points[origins[-1] :]:
        p.value = 10000
    after = compare(points, q, origins[:-1], BASE)
    assert select(before) == select(after) == "seasonal"
    for name in BASE:
        assert before[name]["scores"] == after[name]["scores"]
        assert before[name]["by_lead"] == after[name]["by_lead"]


def test_fitted_models():
    points = observations()
    points[17].value = None
    q = Scope(outlet_id=1)
    first, _ = evaluate(points, q)
    cuts, _ = split(points, q)
    for p in points[cuts[-1] :]:
        p.value = 33333
    changed, _ = evaluate(points, q)
    assert first["selected"] == changed["selected"]
    for name in ("tree_3", "tree_5", "ses_02", "ses_06"):
        assert changed["validation"][name]["scores"] == first["validation"][name]["scores"]
        assert first["validation"][name]["scores"]["n"] == 21
        f, _ = fit(name, points[:112], "day")
        predicted = f(7)
        assert len(predicted) == 7 and min(predicted) >= 0
        points[112].value = 33333
        assert fit(name, points[:112], "day")[0](7) == pytest.approx(predicted)
    simple = observations(7)
    level = 2
    for y in [4, 6, 8, 10, 12, 14]:
        level = 0.2 * y + 0.8 * level
    assert fit("ses_02", simple, "day")[0](2) == pytest.approx([level, level])


def test_capability_limits_and_late_credits():
    assert forecast_value(19.125, "revenue") == "19.12"
    assert forecast_value(1 / 3, "demand") == "0.333333"
    with pytest.raises(Unavailable):
        supported(catalogue("A1"), Scope(outlet_id=1))
    q = Scope(outlet_id=1, target="revenue")
    with pytest.raises(Unavailable):
        supported(catalogue("A2"), q)
    session = MagicMock()
    session.execute.return_value.mappings.return_value = [dict(day=START, value=None)]
    with pytest.raises(Unavailable, match="IMMATURE"):
        extract(session, catalogue("B-full"), q)
    assert "r.last_day=o.business_date" in str(session.execute.call_args.args[0])
    with pytest.raises(ValueError):
        Point(day=START, value=-1, state="observed")


def test_recipe_units_and_reorder():
    r = dict(
        recipe_id=1,
        dish_id=1,
        planned_portions=1,
        yield_portions=4,
        ingredient_id=1,
        name="grain",
        unit="g",
        input_qty=80,
    )
    missing, items = convert([r], {1: Decimal("2.5")})
    assert not missing and items[0].required == 50
    assert convert([r | dict(unit=None)], {1: 2}) == ([1], [])
    assert convert([], {1: 2}) == ([1], [])
    item = SimpleNamespace(
        ingredient_id=1,
        unit="g",
        lead_days=2,
        position=15,
        through_lead=20,
        due=5,
        reserved=10,
        safety=7,
        pack=10,
        threshold=25,
    )
    advice = suggest(item, [10, 11, 200])
    assert advice.threshold == 28 and advice.packs == 2
    assert suggest(item, [10]).reason == "LEAD_OUTSIDE_FORECAST"


def test_forecast_authorization():
    with TestClient(build(MagicMock())) as client:
        for suffix in ("forecasts", "model-runs", "forecasts/history", "forecasts/ingredients"):
            assert client.get(URL + "/" + suffix, params={"outlet_id": 1}).status_code == 401
        operations = [
            op
            for path in client.app.openapi()["paths"].values()
            for op in path.values()
            if "Forecasting" in op.get("tags", [])
        ]
        assert len(operations) == 6 and all(op["security"] for op in operations)
        assert client.post(URL + "/forecasts").status_code == 405

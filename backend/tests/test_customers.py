from datetime import date
from decimal import Decimal as D

import pytest
from sklearn.metrics import adjusted_rand_score
from test_api import config

from app.customers.analytics import Period, aggregate, scores, window
from app.customers.clustering import evaluate
from app.customers.router import Buyer, Cell, Totals
from app.main import create_app


def test_customer_oracle():
    jan = date(2024, 1, 1)
    feb = date(2024, 2, 1)
    mar = date(2024, 3, 1)
    q = Period(start=feb, end=date(2024, 4, 5))

    def line(i, t, day, outlet, dish, amount):
        return i, t, day, outlet, "catering", "catering", dish, 3, 1, D(amount)

    data = [
        line(1, 1, feb, 1, 2, 12),
        line(1, 1, feb, 1, 3, 18),
        line(1, 2, mar, 2, 4, 0),
        line(2, 3, feb, 2, 4, 10),
        line(None, 4, feb, 2, 4, 40),
    ]
    totals, people, cells, features = aggregate(q, 4, {1: jan, 2: feb, 3: jan}, data)
    t = Totals(**totals)
    assert (t.active, t.new, t.returning, t.inactive, t.never_observed) == (2, 1, 1, 1, 1)
    assert t.repeat_pct == 50 and t.coverage_pct == 75 and t.revenue_coverage_pct == 50
    assert t.aov == D("13.333333") and t.median_spend == 20 and t.top_pct == 75
    assert features == {1: (35, 2, 30), 2: (64, 1, 10)}
    buyer = Buyer(**people[0])
    assert buyer.preferences["dish"] == [2, 3, 4] and buyer.preferences["outlet"] == [1]
    assert buyer.average_gap_days == 29 and buyer.first_observed == jan
    assert [Cell(**c).retention_pct for c in cells] == [50, 50, None, None, 0, None]
    assert max(c["month"] for c in cells) == date(2024, 4, 1)


def test_no_purchase():
    t, b, c, f = aggregate(window(date(2025, 1, 1)), 5, {}, [])
    assert not (b or c or f) and t["aov"] is None and t["repeat_pct"] is None
    assert evaluate(f)[0]["reason"] == "NO_PURCHASES"


def test_rfm_ties():
    f = {1: (1, 1, D(-1)), 2: (1, 1, D(-1)), 3: (99, 1, D(5))}
    ranks = scores(f)
    assert ranks[1] == ranks[2] == [3, 2, 2] and ranks[3] == [1, 2, 3]
    assert evaluate(f)[0]["reason"] == "SMALL_POPULATION"


def test_no_information():
    assert evaluate(dict.fromkeys(range(90), (1, 1, D(0))))[0]["reason"] == "LOW_VARIATION"
    with pytest.raises(ValueError):
        evaluate({1: (0, 1, D(1))})


def test_customer_fit():
    f = {i: ((1 if i < 40 else 115) + i % 3, 1, D(800 + i if i < 40 else -i)) for i in range(80)}
    a, labels = evaluate(f)
    b, other = evaluate(dict(reversed(list(f.items()))))
    eligible = [
        r
        for r in a["candidates"]
        if min(r["sizes"]) >= 5 and r["ari"] >= 0.7 and r["silhouette"] > 0
    ]
    best = max(eligible, key=lambda r: (r["silhouette"], -r["k"]))
    assert a["selected"] == b["selected"] == best["k"]
    assert adjusted_rand_score(list(labels.values()), [other[i] for i in labels]) == 1
    assert sum(D(p["revenue"]) for p in a["profiles"]) == sum(r[2] for r in f.values())
    assert sum(p["count"] for p in a["profiles"]) == 80
    assert a["keep"] == [True, False, True]
    assert len(a["candidates"]) == 5 and a["candidates"][0]["ari"] >= 0.7
    assert len({p["label"] for p in a["profiles"]}) >= 2


def test_customer_openapi():
    paths = create_app(config(app_env="development")).openapi()["paths"]
    routes = [v for k, v in paths.items() if "/customers/" in k]
    assert len(routes) == 5 and all(set(v) == {"get"} for v in routes)
    with pytest.raises(ValueError):
        Period(start="2025-01-01", end="2025-01-01")


@pytest.mark.parametrize("code", ["A1", "A2", "B-small", "B-full", "B-work"])
def test_customer_contract(code):
    from contextlib import nullcontext
    from hashlib import sha256
    from unittest.mock import MagicMock, patch

    from fastapi.testclient import TestClient

    from app.etl.source import catalogue
    from app.resources import describe

    src = catalogue(code)
    cfg = config(
        app_env="development",
        operator_sha256=sha256(b"temporary").hexdigest(),
        operator_releases=[code],
    )
    app = create_app(cfg, lambda _: MagicMock())
    q = window(date(2025, 1, 1))
    result = aggregate(
        q, 2, {1: q.start}, [(1, 1, q.start, 1, "delivery", "restaurant", 1, 1, 2, D(17))]
    )
    prefix = "app.customers.router."
    with (
        TestClient(app) as client,
        patch(prefix + "access", return_value=nullcontext((None, 1))),
        patch(prefix + "context", return_value=describe(src, 1)),
        patch(prefix + "extract", return_value=result) as read,
    ):
        path = f"/api/v1/datasets/{src.scope}/customers/"
        params = dict(start=q.start.isoformat(), end=q.end.isoformat())
        assert client.get(path + "summary", params=params).status_code == 401
        client.headers["Authorization"] = "Bearer temporary"
        assert client.get(path + "rfm", params=params | {"dish_id": 1}).status_code == 422
        assert (
            client.get(path.replace(src.scope, "other") + "rfm", params=params).status_code == 404
        )
        for route in ("summary", "rfm"):
            r = client.get(path + route, params=params)
            assert r.status_code == 200
            data = r.json()
            if code.startswith("A"):
                assert data["reason"] == "NO_STABLE_IDENTITY"
                read.assert_not_called()
            else:
                assert data["totals"]["identified_revenue"] == "17"
                assert "pseudonym" not in r.text
                assert len(data["buyers"]) == int(route == "rfm")

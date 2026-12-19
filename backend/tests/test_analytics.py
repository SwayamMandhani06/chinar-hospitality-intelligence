import json
from datetime import date
from decimal import Decimal
from fractions import Fraction
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from scripts.verify_analytics import overview_checks, server
from sqlalchemy.exc import OperationalError
from sqlalchemy.exc import TimeoutError as PoolTimeout
from test_api import config
from test_resources import AUTH, BASE, URL, build

from app.analytics import queries, service
from app.analytics.metrics import display, financial, ratio
from app.analytics.periods import buckets, previous
from app.analytics.schemas import Menu, Overview, Peak, Trend
from app.etl.source import catalogue
from app.resources import describe


def test_overview_failure_diagnostics(monkeypatch, caplog, capsys):
    from app.analytics import router

    class Cancellation(Exception):
        sqlstate = "57014"
        diag = MagicMock(message_primary="canceling statement due to statement timeout private")

    def fail(request, src):
        if src.code == "A2":
            raise PoolTimeout("private pool detail")
        raise OperationalError(
            "WITH allocations AS private", {"private": 1}, Cancellation("private")
        )

    monkeypatch.setattr(router, "access", fail)
    codes = ["B-small", "A2"]
    with server(MagicMock(), config(app_env="development"), codes) as client:
        with pytest.raises(ExceptionGroup) as caught:
            overview_checks(client, [catalogue(code) for code in codes])
    failures = [exc.args[0] for exc in caught.value.exceptions]
    assert len(failures) == 6
    events = {
        event["request_id"]: event
        for record in caplog.records if record.name == "uvicorn.error.chinar"
        for event in [json.loads(record.message)] if event["status"] == 503
    }
    assert len(events) == 6
    for release, path, status, request_id in failures:
        assert (path, status) == ("/overview", 503)
        event = events[request_id]
        assert event["release"] == release
        expected = "pool_timeout" if release == "A2" else "allocations_57014_statement_timeout"
        assert event["failure_code"] == expected
    output = capsys.readouterr().out
    assert output.count("sequential") == 2 and output.count("concurrent") == 4
    assert "private" not in output + caplog.text


def test_hand_ledger():
    row = dict(
        orders=2,
        lines=3,
        quantity=4,
        gross=150,
        tax=7,
        discount=10,
        discounted=1,
        refund=20,
        refunded=1,
        full_refunds=0,
        cogs=48,
        expenses=20,
        loss=5,
    )
    n, items = financial(row)
    assert [
        n[k]
        for k in (
            "K01",
            "K02",
            "K03",
            "K04",
            "K05",
            "K07",
            "K08",
            "K09",
            "K10",
            "K11",
            "K13",
            "K33",
        )
    ] == [150, 120, 120, 2, 60, 48, 72, 60, 47, 40, 5, 20]
    assert n["partial_refunds"] == 1 and n["discount_frequency_pct"] == 50
    assert n["items_per_order"] == 2 and n["average_discount"] == 10
    assert n["refund_value_pct"] == Fraction(100, 7)
    assert all(isinstance(m.model_dump(mode="json")["value"], str) for m in items)


def test_cost_coverage_and_unknown_money():
    row = dict(orders=1, lines=1, gross=3, cogs=None)
    n, items = financial(row)
    assert n["K03"] == 3 and n["K08"] is n["K10"] is None
    assert next(m for m in items if m.id == "K07").reason == "MISSING_COST"
    n, _ = financial(row, currency=None)
    assert n["K04"] == 1 and n["K01"] is n["K05"] is None
    n, _ = financial({**row, "cogs": 1}, operating=False)
    assert n["K08"] == 2 and n["K10"] is n["K33"] is None


def test_credits_do_not_erase_production():
    n, _ = financial(
        dict(orders=1, lines=1, gross=40, refund=40, refunded=1, full_refunds=1, cogs=12)
    )
    assert (n["K04"], n["K05"], n["K08"], n["K09"], n["full_refunds"]) == (1, 0, -12, None, 1)
    assert ratio(10, -3) is None and ratio(0, 0) is None
    assert financial({})[0]["K05"] is None
    assert financial({}, failure="OUTSIDE_COVERAGE")[0]["K01"] is None


def test_exact_yield_and_unknowns():
    target = {}
    for _ in range(3):
        queries.add_fraction(target, "cogs", dict(known=True, amount=Decimal(1), divisor=3))
    assert target["cogs"] == 1
    assert display(Fraction(2, 3)) == Decimal("0.666667")
    for known in (False, True):
        queries.add_fraction(target, "cogs", dict(known=known, amount=Decimal(2), divisor=7))
        assert target["cogs"] is None


@pytest.mark.parametrize(
    "start,end,method,expected",
    [
        ("2024-03-01", "2024-03-04", "previous", ("2024-02-27", "2024-03-01")),
        ("2024-03-01", "2024-04-01", "month", ("2024-02-01", "2024-03-01")),
        ("2024-02-29", "2024-03-01", "year", None),
        ("2024-01-01", "2025-01-01", "year", ("2023-01-01", "2024-01-01")),
        ("2024-03-01", "2024-03-16", "month", ("2024-02-01", "2024-02-16")),
        ("2024-03-31", "2024-04-01", "month", None),
    ],
)
def test_comparable_dates(start, end, method, expected):
    span = previous(Overview(start=start, end=end, compare=method))
    assert (tuple(map(str, span)) if span else None) == expected


@pytest.mark.parametrize(
    "grain,count", [("day", 4), ("week", 2), ("month", 2), ("quarter", 2), ("year", 2)]
)
def test_clipped_periods(grain, count):
    windows = list(buckets(Trend(start="2023-12-30", end="2024-01-03", grain=grain)))
    assert len(windows) == count
    assert windows[0][1] == date(2023, 12, 30) and windows[-1][2] == date(2024, 1, 3)
    assert all(a[2] == b[1] for a, b in zip(windows, windows[1:], strict=False))
    if grain == "week":
        assert windows[0][0] == "2023-12-25"


@pytest.fixture(scope="module")
def http():
    with TestClient(build(MagicMock()), headers=AUTH) as c:
        yield c


@pytest.mark.parametrize(
    "path",
    [
        "overview",
        "insights",
        "sales/trends",
        "sales/menu",
        "sales/peaks",
        "profitability",
        "orders/{id}",
    ],
)
def test_contract(http, path):
    op = http.app.openapi()["paths"][BASE + "/{dataset_id}/" + path]["get"]
    assert op["security"] and "409" in op["responses"]
    actual = path.replace("{id}", "1")
    assert http.get(URL + "/" + actual, headers={"Authorization": "Bearer bad"}).status_code == 401
    assert (
        http.get(
            BASE + "/" + catalogue("B-full").scope + "/" + actual,
            params={} if "orders" in path else {"start": "2024-01-01", "end": "2024-01-02"},
        ).status_code
        == 404
    )


@pytest.mark.parametrize(
    "path",
    [
        "overview?status=open",
        "sales/menu?limit=201",
        "overview?start=2024-01-04",
        "sales/trends?grain=hour",
        "sales/menu?rank=expenses",
        "overview?outlet_id=0",
        "profitability?group=customer",
        "overview?unknown=1",
        "overview?segment=restaurant&segment=catering",
    ],
)
def test_invalid_filters(http, path):
    assert http.get(URL + "/" + path + "&start=2024-01-01&end=2024-01-02").status_code == 422


def test_bad_interval(http):
    assert http.get(URL + "/overview?start=2024-01-03&end=2024-01-02").status_code == 422


def test_comparable_leap_month():
    q = Overview(start="2024-02-01", end="2024-03-01", compare="year")
    assert previous(q) == (date(2023, 2, 1), date(2023, 3, 1))


def test_http_report(http, monkeypatch):
    from contextlib import nullcontext

    from app.analytics import router

    session = MagicMock()
    monkeypatch.setattr(router, "access", lambda *_: nullcontext((session, 1)))
    monkeypatch.setattr(router, "receipt", lambda *_: 1)
    monkeypatch.setattr(router, "metadata", lambda s, src, rev: describe(src, rev))
    monkeypatch.setattr(queries, "coverage", lambda s, q: {q.start})
    monkeypatch.setattr(queries, "charges", lambda *_: None)
    monkeypatch.setattr(
        queries,
        "sales",
        lambda *_: {
            "total": {
                "orders": 1,
                "gross": 15,
                "tax": 1,
                "discount": 2,
                "refund": 3,
                "cogs": 7,
                "lines": 1,
            }
        },
    )
    response = http.get(URL + "/overview?start=2024-01-01&end=2024-01-02")
    assert response.status_code == 200
    data = response.json()
    assert data["context"]["currency"] == "INR" and data["context"]["revision"] == 1
    assert data["filters"]["start"] == "2024-01-01"
    values = {m["id"]: m["value"] for m in data["periods"][0]["measures"]}
    assert values["K03"] == "10.000000" and values["K08"] == "3.000000"
    assert data["comparison"]["growth"]["value"] == "0.000000"


def test_observation_gaps(monkeypatch):
    q = Trend(start="2013-10-03", end="2013-10-06")
    ctx = describe(catalogue("A2"), 1)
    monkeypatch.setattr(
        queries, "observations", lambda *_: {"2013-10-04": dict(days=1, servings=0, observations=7)}
    )
    data = service.report(MagicMock(), ctx, q, "example")
    assert [p.coverage for p in data.periods] == ["outside", "observed", "missing"]
    assert [p.measures[0].value for p in data.periods] == [None, 0, None]
    assert all(len(p.measures) == 1 and p.measures[0].id == "K29" for p in data.periods)


@pytest.mark.parametrize(
    "code,query",
    [
        ("A1", Menu),
        ("A2", Menu),
        ("A2", Peak),
    ],
)
def test_public_restrictions(code, query):
    from fastapi import HTTPException

    ctx = describe(catalogue(code), 1)
    with pytest.raises(HTTPException) as exc:
        service.validate(MagicMock(), ctx, query(start="2024-01-01", end="2024-01-02"))
    assert exc.value.status_code == 422


def test_ranks_and_shares(monkeypatch):
    ctx = describe(catalogue("B-small"), 1)
    session = MagicMock()
    session.execute.return_value = [(10, "Ten"), (3, "Three")]
    session.scalar.return_value = 1
    monkeypatch.setattr(queries, "coverage", lambda *_: {date(2024, 1, 1)})
    monkeypatch.setattr(
        queries,
        "sales",
        lambda *_: {k: dict(orders=1, lines=1, gross=50, quantity=1, cogs=15) for k in ("10", "3")},
    )
    q = Menu(start="2024-01-01", end="2024-01-02", limit=1)
    r = service.report(session, ctx, q, "request")
    p = r.periods[0]
    values = {m.id: m.value for m in p.measures}
    assert r.truncated and p.rank == 1 and p.key == "3" and "Tie" in r.warnings[-1]
    assert values["K27"] == 35 and values["K05"] is None and values["K10"] is None
    assert values["revenue_share_pct"] == 50 and values["order_share_pct"] == 100
    peaks = service.report(session, ctx, Peak(start=q.start, end=q.end), "request")
    assert len(peaks.periods) == 2 and all(p.peak for p in peaks.periods)


def test_evidence_and_gap(monkeypatch):
    ctx = describe(catalogue("B-small"), 1)
    session = MagicMock()
    q = Overview(start="2024-01-02", end="2024-01-03")
    monkeypatch.setattr(queries, "coverage", lambda s, q: {q.start})
    monkeypatch.setattr(queries, "charges", lambda *_: None)
    monkeypatch.setattr(
        queries,
        "sales",
        lambda s, q: {"total": dict(orders=1, lines=1, gross=25 * q.start.day, cogs=10)},
    )
    r = service.report(session, ctx, q, "request", True)
    assert r.insight.direction == "higher" and r.comparison.growth.value == 100
    assert r.comparison.change.value == 25 and "revision=1" in r.insight.evidence_path
    monkeypatch.setattr(queries, "coverage", lambda *_: {date(2024, 1, 2)})
    r = service.report(session, ctx, q, "request", True)
    assert r.insight is None and r.comparison.growth.reason == "INCOMPLETE_PERIOD"
    monkeypatch.setattr(queries, "coverage", lambda s, q: {q.start})
    monkeypatch.setattr(queries, "sales", lambda *_: {})
    r = service.report(session, ctx, q, "request", True)
    assert r.insight is None and r.comparison.growth.reason == "ZERO_DENOMINATOR"

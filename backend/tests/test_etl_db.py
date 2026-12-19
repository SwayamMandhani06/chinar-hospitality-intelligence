from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import pytest
from disposable import disposable
from scripts.hospitality.schema import Config
from scripts.hospitality.simulate import generate
from scripts.hospitality.validate import Invalid
from sqlalchemy import text
from test_resources import AUTH, BASE, build, live

from alembic import command
from app.etl import pipeline, storage
from app.etl.source import release

pytestmark = pytest.mark.integration


def test_import_rollback_replay_and_concurrency(tmp_path, monkeypatch):
    generate(Config(), tmp_path / "small")
    src = release("B-small", tmp_path / "small")
    with disposable() as (cfg, engines):
        command.upgrade(cfg, "head")
        e = engines["runtime"]
        storage.register(engines["owner"], src, e.url.username)

        def fault(step):
            if step.startswith("movement "):
                raise RuntimeError("injected")

        with pytest.raises(RuntimeError, match="injected"):
            pipeline.run(e, src, progress=fault)
        with storage.runtime(e, src) as s:
            assert storage.history(s)[0]["status"] == "failed"
            assert storage.scalar(s, "SELECT count(*) FROM sales_order") == 0
            assert storage.scalar(s, "SELECT count(*) FROM source_row") == 0
            assert storage.scalar(s, "SELECT revision FROM dataset") == 0
        # Reproduce the durable state left by process termination before publication.
        abandoned, base = storage.attempt(e, src)
        assert base == 0
        before_receipt = []
        original = pipeline.load.reconcile

        def observe(s, stage):
            result = original(s, stage)
            assert storage.scalar(s, "SELECT revision FROM dataset") == 0
            assert (
                storage.scalar(s, "SELECT status FROM import_batch WHERE id=:b", b=stage.batch)
                == "committing"
            )
            before_receipt.append(storage.scalar(s, "SELECT clock_timestamp()"))
            return result

        monkeypatch.setattr(pipeline.load, "reconcile", observe)
        with ThreadPoolExecutor(2) as pool:
            results = list(pool.map(lambda _: pipeline.run(e, src), range(2)))
        monkeypatch.setattr(pipeline.load, "reconcile", original)
        assert len(before_receipt) == 1
        results.sort(key=lambda r: r["status"])
        result, replay = results
        assert result["status"] == "committed" and replay["status"] == "replayed"
        assert result["batch"] == replay["receipt"]
        assert result["read"] == result["persisted"]["source_row"]
        assert result["persisted"]["purchase"] == result["persisted"]["purchase_line"]
        e.dispose()
        checked = pipeline.run(e, src, check_only=True)
        assert checked["inr"] == result["inr"]
        assert checked["millipaise"] == result["millipaise"]
        with storage.runtime(e, src) as s:
            attempts = storage.history(s)
            assert [x["status"] for x in attempts] == ["replayed", "committed", "failed", "failed"]
            assert attempts[2]["id"] == abandoned and attempts[2]["action"] == "interrupted"
            assert attempts[1]["finished_at"] >= before_receipt[0]
            assert result["persisted"]["audit_entry"] == 3
            assert attempts[1]["accepted"] == result["read"]
            assert storage.scalar(s, "SHOW enable_nestloop") == "on"
        with e.connect() as c:
            assert c.scalar(text("SELECT count(*) FROM source_row")) == 0
        with pytest.raises(Invalid):
            pipeline.run(e, replace(src, meta={**src.meta, "version": "99"}))
        with pytest.raises(Invalid):
            pipeline.run(engines["reader"], src)


@pytest.fixture
def public_releases(tmp_path, monkeypatch):
    """Fixture manifests are trusted only under the test's temporary module overrides."""
    import csv
    import json

    from scripts.hospitality.files import DATA, inventory

    from app.etl import public, source

    for directory in ("manifests", "evidence", "raw/A1", "raw/A2"):
        (tmp_path / directory).mkdir(parents=True)
    monkeypatch.setattr(public, "DATA", tmp_path)
    monkeypatch.setattr(source, "DATA", tmp_path)
    pins = {}
    monkeypatch.setattr(source, "PINS", pins)

    def fixture(code, content, checks, dates):
        meta = json.loads((DATA / "manifests" / f"{code}.json").read_text())
        meta.update(
            dataset_id=f"fixture-{code}",
            name=f"Fictional {code} adapter QA fixture",
            date_coverage=dates,
            files={},
            source_url=f"fixture-{code}",
            authors="Test authors",
            publisher="Local synthetic test",
            doi="not a publisher release",
            redistribution="Fictional records only",
        )
        files = {}
        pins[code] = {}
        for name, rows in content.items():
            path = tmp_path / "raw" / code / name
            with path.open("w", newline="", encoding="utf8") as f:
                writer = csv.DictWriter(f, list(rows[0]), delimiter=";" if code == "A2" else ",")
                writer.writeheader()
                writer.writerows(rows)
            info = inventory(path, len(rows))
            pins[code][name] = ("test", info["sha256"])
            files[name] = dict(
                fields=list(rows[0]),
                separator=";" if code == "A2" else ",",
                duplicate_records=len(rows) - len({tuple(r.values()) for r in rows}),
            )
            meta["files"][name] = info
        (tmp_path / "manifests" / f"{code}.json").write_text(json.dumps(meta))
        (tmp_path / "evidence" / f"{code}.profile.json").write_text(
            json.dumps(dict(source=meta, files=files, checks=checks))
        )
        del meta["date_coverage"]
        for spec in meta["files"].values():
            del spec["rows"]
        (tmp_path / "raw" / code / "source.json").write_text(json.dumps(meta))
        return release(code)

    receipt = dict(
        Receipt_ID="first",
        Store_Num="001",
        Date="01/01/24",
        Start_Time="12:00",
        End_Time="12:05",
        Sub_Total="4",
        Discount_Amt="0",
        Tax="0",
        Total="4",
        Return="0",
        Drive_Thru="0",
        **dict.fromkeys(public.PRIVATE, "never persist"),
    )
    item = dict(Receipt_ID="first", Inv_Num="999", Price="2", Sales_Total="2", Count="1")
    a1 = fixture(
        "A1",
        {
            "Receipt.csv": [receipt, dict(receipt, Receipt_ID="second")],
            "Menu_item.csv": [dict(Inv_Num="001")],
            "Ingredient.csv": [dict(Ingredient_ID="1")],
            "Ing_in_item.csv": [dict(Ingredient_ID="1", Inv_Num="001", Unit="g", Quantity="1")],
            "Item_on_receipt.csv": [item, item, dict(item, Inv_Num="001")],
        },
        dict(
            header_ids_without_items=1,
            item_without_menu=2,
            matched_id_sales_differ_from_last_subtotal=1,
        ),
        ["2024-01-01"] * 2,
    )
    day = dict(
        DEMAND_DATE="1.1.2024",
        TOTAL=0,
        TOTAL_FISCHPROD=0,
        TOTAL_FLEISCH=0,
        **dict.fromkeys(public.PRODUCTS, 0),
        **dict.fromkeys(public.DAYS, 0),
    )
    a2 = fixture(
        "A2",
        {
            "data_preprocessed.csv": [
                dict(day, Montag=1),
                dict(day, DEMAND_DATE="1.3.2024", Mittwoch=1),
            ]
        },
        {"gap_dates": ["2024-01-02"]},
        ["2024-01-01", "2024-01-03"],
    )
    return a1, a2


def test_isolated_public_observations(public_releases):
    from app.database import scoped_session

    a1, a2 = public_releases
    with disposable() as (cfg, engines):
        command.upgrade(cfg, "head")
        e = engines["runtime"]
        for src in (a1, a2):
            storage.register(engines["owner"], src, e.url.username)
        with ThreadPoolExecutor(2) as pool:
            first, second = pool.map(lambda src: pipeline.run(e, src), [a1, a2])
        assert first["issues"]["possible_repeat"] == 1
        assert first["persisted"]["receipt_observation"] == 2
        assert first["persisted"]["item_observation"] == 1
        assert second["controls"]["zeros"] == 14
        assert second["controls"]["gaps"] == ["2024-01-02"]
        assert "never persist" not in str(first)
        with storage.runtime(e, a1) as s:
            assert storage.scalar(s, "SELECT count(*) FROM daily_demand") == 0
            assert (
                storage.scalar(s, "SELECT count(*) FROM source_row WHERE outcome='quarantined'")
                == 5
            )
            assert storage.scalar(s, "SELECT count(*) FROM sales_order") == 0
            assert any(x["error_code"] == "no_items" for x in storage.issues(s))
        with storage.runtime(e, a2) as s:
            assert storage.scalar(s, "SELECT count(*) FROM receipt_observation") == 0
            assert storage.scalar(s, "SELECT count(*) FROM daily_demand") == 14
        with scoped_session(e, "absent") as s:
            assert storage.scalar(s, "SELECT count(*) FROM import_batch") == 0
        path = a2.root / "data_preprocessed.csv"
        path.write_bytes(path.read_bytes() + b"\n")
        with pytest.raises(Invalid):
            pipeline.run(e, a2)
        with storage.runtime(e, a2) as s:
            assert storage.history(s)[0]["status"] == "invalid"
            assert storage.scalar(s, "SELECT count(*) FROM daily_demand") == 14


@pytest.mark.parametrize(
    "fault",
    ["sales controls", "closing quantity", "event duplication", "raw loss", "prepared loss"],
)
def test_reconciliation_blocks_mapping_error(tmp_path, monkeypatch, fault):
    """Corrupt the projection after source validation while keeping SQL types and FKs valid."""
    generate(Config(), tmp_path / "small")
    src = release("B-small", tmp_path / "small")
    original = pipeline.Stage.fact

    def corrupt(stage, table, *args, **fields):
        if table == "expense" and fault == "sales controls":
            fields["amount"] += 1
        if table == "expense" and fault == "event duplication" and fields["event_id"]:
            fields.update(event_id=None, kind="other_overhead")
        if table == "closing_control" and fault == "closing quantity":
            fields["qty"] += 1
        if table == "waste" and fault == "raw loss" and fields["movement_id"]:
            fields["qty"] += 1
        if table == "waste" and fault == "prepared loss" and fields["batch_id"]:
            fields["cost_numerator"] += 1
        original(stage, table, *args, **fields)

    monkeypatch.setattr(pipeline.Stage, "fact", corrupt)
    with disposable() as (cfg, engines):
        command.upgrade(cfg, "head")
        engine = engines["runtime"]
        storage.register(engines["owner"], src, engine.url.username)
        with pytest.raises(Invalid, match=fault):
            pipeline.run(engine, src)
        with storage.runtime(engine, src) as s:
            attempt = storage.history(s)[0]
            assert (attempt["status"], attempt["action"]) == ("failed", "reconciliation")
            assert storage.scalar(s, "SELECT revision FROM dataset") == 0
            assert storage.scalar(s, "SELECT count(*) FROM source_row") == 0
            assert storage.scalar(s, "SELECT count(*) FROM movement") == 0

def test_public_fixture_validation(public_releases):
    """Exercise actual adapters and publisher-pin comparison with fictional inputs."""
    a1, a2 = public_releases
    first, second = map(pipeline.preview, (a1, a2))
    assert first["outcomes"]["quarantined"] == 5
    assert second["mapped"]["daily_demand"] == 14
    assert second["controls"]["gaps"] == ["2024-01-02"]
    assert second["controls"]["zeros"] == 14
    path = a2.root / "data_preprocessed.csv"
    path.write_bytes(path.read_bytes() + b"\n")
    with pytest.raises(Invalid):
        pipeline.preview(a2)


def test_live_public_import_boundary(public_releases, monkeypatch):
    """Real HTTP, real PostgreSQL; test-only pins and an injected failure after COPY."""
    from datetime import datetime

    a1, a2 = public_releases
    one, two = (BASE + "/" + src.scope for src in (a1, a2))

    def upload(client, src, *, corrupt=False):
        return client.post(
            BASE + "/" + src.scope + "/imports/preview?mapping=hospitality/1",
            files=[
                ("files", (name, (src.root / name).read_bytes() + (b"x" if corrupt else b"")))
                for name in src.files
            ],
        )

    def confirm(client, url, preview):
        return client.post(
            url + "/imports/" + preview["attempt"] + "/commit",
            json={
                "token": preview["token"],
                "digest": preview["digest"],
                "expected_revision": preview["context"]["revision"],
                "expires": int(datetime.fromisoformat(preview["expires_at"]).timestamp()),
            },
            headers={"Idempotency-Key": preview["idempotency_key"]},
        )

    with disposable() as (cfg, engines):
        command.upgrade(cfg, "head")
        engine = engines["runtime"]
        for src in (a1, a2):
            storage.register(engines["owner"], src, engine.url.username)
        app = build(engine)
        app.state.settings.operator_releases = ["A1", "A2"]
        with live(app) as client:
            assert upload(client, a2).status_code == 401
            client.headers.update(AUTH)
            assert upload(client, a1).status_code == 413
            assert upload(client, a2, corrupt=True).json()["status"] == "invalid"
            response = upload(client, a2)
            assert response.status_code == 200, response.text
            preview = response.json()
            assert preview["status"] == "ready"
            assert preview["digest"] == a2.identity
            assert preview["report"]["read"] == 2
            assert preview["report"]["mapped"]["daily_demand"] == 14
            assert "DEMAND_DATE" in preview["report"]["columns"]["data_preprocessed.csv"]
            assert preview["context"]["currency"] is None
            assert client.get(two).json()["context"]["revision"] == 0
            assert client.get(two + "/imports").json()["items"] == []
            assert confirm(client, one, preview).status_code == 404
            assert client.get(one + "/imports").json()["items"] == []
            path = a2.root / "data_preprocessed.csv"
            original_bytes = path.read_bytes()
            path.write_bytes(original_bytes + b"x")
            assert confirm(client, two, preview).status_code == 409
            path.write_bytes(original_bytes)
            assert client.get(two + "/imports").json()["items"] == []

            original = pipeline.load.reconcile

            def fault(session, stage):
                original(session, stage)
                assert storage.scalar(session, "SELECT count(*) FROM daily_demand") == 14
                assert storage.scalar(session, "SELECT revision FROM dataset") == 0
                assert storage.scalar(session, "SELECT status FROM import_batch") == "committing"
                raise Invalid("fixture injected reconciliation failure")

            with monkeypatch.context() as injected:
                injected.setattr(pipeline.load, "reconcile", fault)
                failure = confirm(client, two, preview)
                assert failure.status_code == 409
                assert "fixture injected" not in failure.text
            with storage.runtime(engine, a2) as session:
                for table in ("daily_demand", "dish", "outlet", "source_row", "issue"):
                    assert storage.scalar(session, f"SELECT count(*) FROM {table}") == 0
                assert storage.scalar(session, "SELECT revision FROM dataset") == 0
            failed = client.get(two + "/imports").json()["items"][0]
            assert failed["status"] == "failed"
            detail = client.get(two + "/imports/" + str(failed["id"])).json()
            assert detail["action"] == "reconciliation"
            assert detail["reconciliation"] == "unavailable"

            result = confirm(client, two, preview)
            assert result.status_code == 200, result.text
            receipt = result.json()
            assert receipt["status"] == "committed" and receipt["inserted"] == 22
            assert receipt["context"]["revision"] == 1
            batch = two + "/imports/" + str(receipt["batch"])
            detail = client.get(batch).json()
            assert detail["status"] == "committed"
            assert detail["reconciliation"] == "passed"
            assert detail["rows_read"] == 2 and detail["outcomes"] == {"accepted": 2}
            assert detail["files"] == {name: spec["sha256"] for name, spec in a2.files.items()}
            assert detail["actor"] == engine.url.username
            assert detail["started_at"] <= detail["finished_at"]
            assert client.get(batch + "/issues").json()["items"] == []
            records = client.get(two + "/records/daily-demand").json()
            assert len(records["items"]) == 14
            assert {row["business_date"] for row in records["items"]} == {
                "2024-01-01", "2024-01-03"
            }
            assert all(row["servings"] == 0 for row in records["items"])
            replay = confirm(client, two, preview).json()
            assert replay["status"] == "replayed" and replay["inserted"] == 0
            assert replay["batch"] == receipt["batch"]
            assert replay["attempt_batch"] != receipt["batch"]
            assert client.get(two + "/records/daily-demand").json()["items"] == records["items"]
            assert client.get(two).json()["context"]["last_import"]
            assert client.get(one).json()["context"]["revision"] == 0

            # A1 is CLI-only. Exercise the same service the CLI calls, then read through HTTP.
            first = pipeline.run(engine, a1)
            assert first["outcomes"]["quarantined"] == 5
            assert pipeline.run(engine, a1)["status"] == "replayed"
            assert client.get(one).json()["context"]["import_mode"] == "cli"
            assert "No financial KPIs" in client.get(one).json()["context"]["limitations"]
            headers = client.get(one + "/records/receipt-observation").json()
            assert headers["context"]["currency"] is None and len(headers["items"]) == 2
            assert "never persist" not in str(headers)
            assert len(client.get(one + "/records/item-observation").json()["items"]) == 1
            a1_batch = one + "/imports/" + str(first["batch"])
            detail = client.get(a1_batch).json()
            assert detail["outcomes"] == {"accepted": 3, "quarantined": 5}
            issues = client.get(a1_batch + "/issues").json()["items"]
            assert {"unresolved_menu", "possible_repeat", "no_items"} <= {
                row["error_code"] for row in issues
            }
            assert "never persist" not in str(issues)
            for url, resource in ((one, "daily-demand"), (two, "receipt-observation")):
                assert client.get(url + "/records/" + resource).status_code == 422
                assert client.get(url + "/records/sales-order").status_code == 422
            assert client.get(two + "/records/daily-demand").json()["items"] == records["items"]
            print("Public fixtures: A1 CLI + HTTP reads; A2 HTTP rollback, commit, replay passed")

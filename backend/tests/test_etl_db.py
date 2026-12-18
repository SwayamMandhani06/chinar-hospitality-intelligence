from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import pytest
from disposable import disposable
from scripts.hospitality.schema import Config
from scripts.hospitality.simulate import generate
from scripts.hospitality.validate import Invalid
from sqlalchemy import text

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


def test_isolated_public_observations(tmp_path, monkeypatch):
    """Fixture manifests are trusted only under the test's temporary module overrides."""
    import csv
    import json

    from scripts.hospitality.files import DATA, inventory

    from app.database import scoped_session
    from app.etl import public, source

    for directory in ("manifests", "evidence", "A1", "A2"):
        (tmp_path / directory).mkdir()
    monkeypatch.setattr(public, "DATA", tmp_path)
    monkeypatch.setattr(source, "DATA", tmp_path)
    pins = {}
    monkeypatch.setattr(source, "PINS", pins)

    def fixture(code, content, checks, dates):
        meta = json.loads((DATA / "manifests" / f"{code}.json").read_text())
        meta.update(
            dataset_id=f"fixture-{code}", name="Synthetic QA", date_coverage=dates, files={}
        )
        files = {}
        pins[code] = {}
        for name, rows in content.items():
            path = tmp_path / code / name
            with path.open("w", newline="", encoding="utf8") as f:
                writer = csv.DictWriter(f, list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
            info = inventory(path, len(rows))
            pins[code][name] = ("test", info["sha256"])
            files[name] = dict(
                fields=list(rows[0]),
                separator=",",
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
        (tmp_path / code / "source.json").write_text(json.dumps(meta))
        return release(code, tmp_path / code)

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

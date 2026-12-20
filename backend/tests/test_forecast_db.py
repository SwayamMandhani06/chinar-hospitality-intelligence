"""Lifecycle against a longer isolated simulation, never the development workspace."""

import json
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from uuid import uuid4

import pytest
from disposable import disposable
from scripts.hospitality.files import fingerprint
from scripts.hospitality.schema import Config
from scripts.hospitality.simulate import generate
from scripts.verify_analytics import server
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_api import config

from alembic import command
from app.etl import pipeline, source, storage
from app.forecast.extract import extract
from app.forecast.registry import train
from app.forecast.series import Scope, Unavailable

pytestmark = pytest.mark.integration


def fixture_sources(tmp_path, monkeypatch, days=126):
    # Test-only trust root for the generated longer release. The DB policy
    # still requires the real workspace identifier inside this disposable DB.
    monkeypatch.setattr(source, "DATA", tmp_path)
    root = tmp_path / "generated" / "small"
    meta = generate(Config(days=days), root)
    (tmp_path / "manifests").mkdir()
    (tmp_path / "manifests" / "B-small.json").write_text(json.dumps(meta), encoding="utf8")

    def derive(parent):
        return source.Workspace(
            source.WORK,
            parent.root,
            parent.meta,
            parent.stamp,
            fingerprint(dict(test_parent=parent.identity)),
        )

    monkeypatch.setattr(source, "workspace", derive)
    return source.release("B-small"), source.release("B-work")


def test_forecast_lifecycle(tmp_path, monkeypatch):
    ref, work = fixture_sources(tmp_path, monkeypatch)
    codes = [ref.code, work.code]
    q = Scope(outlet_id=1)
    with disposable() as (cfg, engines):
        command.upgrade(cfg, "head")
        engine = engines["runtime"]
        for src in (ref, work):
            storage.register(engines["owner"], src, engine.url.username)
            assert pipeline.run(engine, src)["status"] == "committed"
        with storage.runtime(engine, work) as s:
            assert len(extract(s, work, q)) == 126
        with patch("app.forecast.registry.evaluate", side_effect=RuntimeError("private")):
            with pytest.raises(Unavailable, match="FIT_FAILED_RuntimeError"):
                train(engine, work, q)
        with storage.runtime(engine, work) as s:
            assert s.scalar(text("SELECT failure FROM model_run")) == "RuntimeError"
            assert s.scalar(text("SELECT count(*) FROM forecast_run")) == 0
        with ThreadPoolExecutor(2) as pool:
            results = list(pool.map(lambda _: train(engine, work, q), range(2)))
        assert sorted(results) == [(2, False), (2, True)]
        assert train(engine, ref, q) == (1, False)
        with pytest.raises(DBAPIError), storage.runtime(engine, ref) as s:
            s.execute(text("DELETE FROM model_run"))
        with engine.connect() as c:
            assert not c.scalar(text("SELECT count(*) FROM forecast_run"))
        settings = config(app_env="development")
        base = "datasets/" + work.scope
        other = "datasets/" + ref.scope

        def get(client, path):
            r = client.get(path, params=dict(outlet_id=1))
            assert r.status_code == 200
            return r.json()

        with server(engine, settings, codes) as client:
            first = get(client, base + "/forecasts")
            assert first["run"]["revision"] == 1 and len(first["predictions"]) == 7
            assert client.get(other + "/model-runs/2").status_code == 404
        engine.dispose()
        with server(engine, settings, codes) as client:
            assert get(client, base + "/forecasts")["predictions"] == first["predictions"]
            r = client.post(
                base + "/suppliers",
                headers={"Idempotency-Key": uuid4().hex},
                json=dict(
                    expected_revision=1, business_date=work.meta["date_coverage"][1], code="Fixture"
                ),
            )
            assert r.status_code == 200 and r.json()["revision"] == 2
            assert client.get(base + "/forecasts", params=dict(outlet_id=1)).status_code == 409
            assert client.get(base + "/model-runs/2").json()["run"]["status"] == "stale"
            assert get(client, other + "/forecasts")["run"]["status"] == "current"
            assert train(engine, work, q) == (3, False)
            assert get(client, base + "/forecasts")["run"]["revision"] == 2
            assert client.get(base + "/model-runs/2").json()["predictions"] == first["predictions"]
        with storage.runtime(engine, ref) as s:
            assert s.scalar(text("SELECT revision FROM dataset")) == 1

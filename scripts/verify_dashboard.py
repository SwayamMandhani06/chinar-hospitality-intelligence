"""Verify protected browser journeys on loopback, with separate disposable mutations."""

import os
import secrets
import shutil
import socket
import subprocess
import threading
import time
from contextlib import contextmanager

import uvicorn
from disposable import disposable
from scripts.api_data import inspect
from scripts.check_stack import ROOT, server
from sqlalchemy import text

from alembic import command
from app.auth import hash_password
from app.config import Settings
from app.database import open_engine
from app.etl import pipeline, storage
from app.etl.source import CHINAR_WORK, RELEASES, WORK, catalogue, release
from app.main import create_app

WEB = "http://127.0.0.1:3001"
CODES = [*RELEASES, WORK, CHINAR_WORK]


def snapshot(engine):
    state = {}
    for code in CODES:
        src = catalogue(code)
        with storage.runtime(engine, src) as session:
            revision = storage.scalar(session, "SELECT revision FROM dataset")
            assert revision == 1 or (code in (WORK, CHINAR_WORK) and revision >= 1)
            assert storage.receipt(session, src)
            counts = [
                storage.scalar(session, "SELECT count(*) FROM " + name)
                for name in ("forecast_run", "segment_run", "segment_assignment", "command")
            ]
            state[code] = [revision, *counts]
    print("Release: revision, forecasts, segment runs, assignments, commands", state)
    assert state["A2"][1] >= 16 and state["B-full"][1] >= 140
    assert state["B-full"][2] and state["B-full"][3]
    assert state[CHINAR_WORK][1] >= 68 and state[CHINAR_WORK][2] >= 1 and state[CHINAR_WORK][3] >= 1
    return state


@contextmanager
def api(engine, cfg, codes):
    settings = cfg.model_copy(
        update={
            "operator_releases": codes,
        }
    )
    app = create_app(settings, lambda _: engine)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 8001))
        service = uvicorn.Server(uvicorn.Config(app, access_log=False, log_level="warning"))
        thread = threading.Thread(target=service.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            deadline = time.monotonic() + 20
            while thread.is_alive() and not service.started and time.monotonic() < deadline:
                time.sleep(0.05)
            assert service.started
            yield
        finally:
            service.should_exit = True
            thread.join(15)
            assert not thread.is_alive()


@contextmanager
def temp_admin(engine):
    username = "e2e_verifier"
    email = "e2e_verifier@local.invalid"
    password = secrets.token_urlsafe(18) + "A1!"
    pw_hash = hash_password(password)
    with engine.begin() as conn:
        user_id = conn.execute(
            text(
                "INSERT INTO admin_user (username, email, display_name, role, password_hash, "
                "is_active, failed_attempts, locked_until) "
                "VALUES (:u, :e, 'Automated Verifier', 'administrator', :p, true, 0, NULL) "
                "ON CONFLICT (username) DO UPDATE SET password_hash = EXCLUDED.password_hash, "
                "is_active = true, failed_attempts = 0, locked_until = NULL RETURNING id"
            ),
            {"u": username, "e": email, "p": pw_hash},
        ).scalar_one()
    try:
        yield username, password
    finally:
        with engine.begin() as conn:
            conn.execute(
                text("UPDATE admin_user SET is_active = false WHERE id = :id"),
                {"id": user_id},
            )
            conn.execute(
                text(
                    "UPDATE auth_session SET revoked_at = now() "
                    "WHERE user_id = :id AND revoked_at IS NULL"
                ),
                {"id": user_id},
            )


def browser(engine, cfg, mode):
    isolated = mode == "disposable"
    codes = [WORK, "A2"] if isolated else CODES
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    assert npm
    with api(engine, cfg, codes), temp_admin(engine) as (username, password):
        env = dict(
            os.environ,
            DASHBOARD_MODE=mode,
            DASHBOARD_USERNAME=username,
            DASHBOARD_PASSWORD=password,
        )
        subprocess.run(
            [npm, "run", "test:e2e", "--", "dashboard.spec.ts"],
            cwd=ROOT / "frontend",
            env=env,
            check=True,
        )


def main():
    if not __debug__:
        raise RuntimeError("Verification requires enabled assertions")
    cfg = Settings()
    assert __debug__ and cfg.app_env == "development" and WEB in cfg.cors_origins
    assert (cfg.db_host, cfg.db_port, cfg.postgres_db, cfg.db_user) == (
        "127.0.0.1",
        5433,
        "chinar_dev",
        "chinar_app",
    )
    assert inspect(cfg)
    engine = open_engine(cfg)
    try:
        before = snapshot(engine)
        web = [
            "node",
            "frontend/node_modules/next/dist/bin/next",
            "start",
            "frontend",
            "-H",
            "127.0.0.1",
            "-p",
            "3001",
        ]
        with server(web, WEB + "/"):
            if os.environ.get("DASHBOARD_SERVE") == "1":
                with api(engine, cfg, CODES):
                    input(f"Open {WEB}/ with your administrator credentials. Press Enter to stop.")
                return
            try:
                browser(engine, cfg, "persistent")
                with disposable() as (config, engines):
                    command.upgrade(config, "head")
                    runtime = engines["runtime"]
                    assert runtime.url.database == config.attributes["disposable"]
                    for code in (WORK, "A2"):
                        src = release(code)
                        storage.register(engines["owner"], src, runtime.url.username)
                        assert pipeline.run(runtime, src)["status"] == "committed"
                    browser(runtime, cfg, "disposable")
                    with storage.runtime(runtime, catalogue(WORK)) as session:
                        assert storage.scalar(session, "SELECT revision FROM dataset") == 3
                    with storage.runtime(runtime, catalogue("A2")) as session:
                        assert storage.receipt(session, catalogue("A2"))
            finally:
                assert before == snapshot(engine), "Unexpected persistent state change"
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()

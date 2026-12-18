"""Exercise a running local UI, API and Compose database. Leaves PostgreSQL running."""

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
API = "http://127.0.0.1:8001/api/v1"


@contextmanager
def server(command: list[str], url: str):
    """Launch a temporary server and clean up only that child process."""
    with subprocess.Popen(command, cwd=ROOT) as child:
        try:
            for _ in range(30):
                time.sleep(0.5)
                if child.poll() is not None:
                    raise RuntimeError(f"Server exited before verification at {url}")
                try:
                    with urlopen(url, timeout=2) as response:
                        if response.status == 200:
                            break
                except (URLError, TimeoutError):
                    continue
            else:
                raise RuntimeError(f"Server did not become ready at {url}")
            yield
        finally:
            if child.poll() is None:
                child.terminate()


def launch_and_check(verify_only: bool = False) -> None:
    api = [
        sys.executable,
        "-m",
        "uvicorn",
        "app.main:create_app",
        "--factory",
        "--app-dir",
        "backend",
        "--host",
        "127.0.0.1",
        "--port",
        "8001",
        "--no-access-log",
    ]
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
    with server(api, API + "/health"), server(web, "http://127.0.0.1:3001/"):
        with urlopen("http://127.0.0.1:8001/openapi.json", timeout=5) as response:
            spec = json.load(response)
        if spec["info"]["title"] != "Chinar Intelligence" or not {
            "/api/v1/health",
            "/api/v1/ready",
        }.issubset(spec["paths"]):
            raise RuntimeError("Expected the Chinar development API on port 8001")
        print("Chinar Intelligence routes confirmed. Frontend HTTP 200.", flush=True)
        main(verify_only)


def probe(route: str, expected: int, field: str, value: str) -> None:
    try:
        response = urlopen(f"{API}/{route}", timeout=12)
    except HTTPError as exc:
        response = exc
    with response:
        if response.status != expected or json.load(response).get(field) != value:
            raise RuntimeError(
                f"Unexpected response for {route}: HTTP {response.status}"
            )
        print(f"{route}: HTTP {response.status}, {value}", flush=True)


def check(offline: bool) -> None:
    probe("health", 200, "status", "ok")
    if offline:
        probe("ready", 503, "code", "DATABASE_UNAVAILABLE")
    else:
        probe("ready", 200, "status", "ready")
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    if not npm:
        raise RuntimeError("npm is required")
    subprocess.run(
        [npm, "run", "test:e2e"],
        cwd=ROOT / "frontend",
        env={**os.environ, "EXPECT_DB_DOWN": "1" if offline else "0"},
        check=True,
    )


def compose(*args: str) -> None:
    subprocess.run(
        [
            "docker",
            "compose",
            "-f",
            str(ROOT / "compose.yaml"),
            "-p",
            "chinar-intelligence",
            *args,
            "postgres",
        ],
        cwd=ROOT,
        check=True,
        timeout=120,
    )


def restore() -> None:
    """Allow a temporarily unavailable Docker engine time to recover."""
    for delay in (0, 2, 5, 10, 20):
        if delay:
            print(f"Retrying Chinar PostgreSQL startup in {delay}s", flush=True)
            time.sleep(delay)
        try:
            compose("start", "--wait", "--wait-timeout", "90")
            return
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            continue
    raise RuntimeError(
        "PostgreSQL recovery unconfirmed. Check Docker Desktop, then run from the project root: "
        "docker compose -p chinar-intelligence -f compose.yaml start --wait postgres"
    )


def main(verify_only: bool = False) -> None:
    check(False)
    if verify_only:
        return
    try:
        compose("stop")
        check(True)
    finally:
        restore()
    check(False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--launch", action="store_true", help="Start temporary API and built UI"
    )
    parser.add_argument(
        "--verify-only",
        action="store_true",
        help="Check healthy services without stopping anything",
    )
    args = parser.parse_args()
    if args.launch:
        launch_and_check(args.verify_only)
    else:
        main(args.verify_only)

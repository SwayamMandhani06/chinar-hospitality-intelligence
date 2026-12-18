"""Run from the project root with python -m scripts.etl."""

import sys
from pathlib import Path


def run():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
    from app.etl.cli import main

    return main()


if __name__ == "__main__":
    raise SystemExit(run())

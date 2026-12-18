import importlib.util
from pathlib import Path
from unittest.mock import Mock

import pytest


def load_script(name):
    path = Path(__file__).resolve().parents[2] / "scripts" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_setup_generates_private_secrets_once(tmp_path):
    setup = load_script("setup_env")
    (tmp_path / "frontend").mkdir()
    for example in [".env.example", "frontend/.env.example"]:
        (tmp_path / example).write_bytes((setup.ROOT / example).read_bytes())
    setup.setup(tmp_path)
    original = (tmp_path / ".env").read_text()
    values = dict(line.split("=", 1) for line in original.splitlines() if "=" in line)
    assert values["DB_PORT"] == "5433"
    assert len(values["DB_PASSWORD"]) == 64
    assert values["DB_PASSWORD"] != values["POSTGRES_PASSWORD"]
    public = (tmp_path / "frontend/.env.local").read_text()
    assert values["DB_PASSWORD"] not in public
    assert values["POSTGRES_PASSWORD"] not in public
    setup.setup(tmp_path)
    assert original == (tmp_path / ".env").read_text()


def test_restore_is_attempted_after_browser_failure(monkeypatch):
    stack = load_script("check_stack")
    check = Mock(side_effect=[None, RuntimeError("browser failure")])
    compose = Mock()
    monkeypatch.setattr(stack, "check", check)
    monkeypatch.setattr(stack, "compose", compose)
    with pytest.raises(RuntimeError, match="browser failure"):
        stack.main()
    assert [c.args for c in compose.call_args_list] == [
        ("stop",), ("start", "--wait", "--wait-timeout", "90")
    ]


def test_restore_retries_engine_errors(monkeypatch):
    stack = load_script("check_stack")
    failure = stack.subprocess.CalledProcessError(1, "docker")
    compose = Mock(side_effect=[failure, None])
    monkeypatch.setattr(stack, "compose", compose)
    monkeypatch.setattr(stack.time, "sleep", Mock())
    stack.restore()
    assert [c.args[0] for c in compose.call_args_list] == ["start", "start"]


def test_restore_reports_persistent_engine_failure(monkeypatch):
    stack = load_script("check_stack")
    compose = Mock(side_effect=stack.subprocess.TimeoutExpired("docker", 120))
    monkeypatch.setattr(stack, "compose", compose)
    monkeypatch.setattr(stack.time, "sleep", Mock())
    with pytest.raises(RuntimeError, match="recovery unconfirmed"):
        stack.restore()
    assert compose.call_count == 5


def test_verify_only_never_changes_services(monkeypatch):
    stack = load_script("check_stack")
    check, compose = Mock(), Mock()
    monkeypatch.setattr(stack, "check", check)
    monkeypatch.setattr(stack, "compose", compose)
    stack.main(verify_only=True)
    check.assert_called_once_with(False)
    compose.assert_not_called()

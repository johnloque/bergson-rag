"""make mcp / make mcp-stop on a stand-in server: no model, no corpus."""

from __future__ import annotations

import json
import socket
import subprocess
import sys

import pytest

from scripts import serve_mcp

SLEEPER = [sys.executable, "-c", "import time; time.sleep(60)"]
LISTENER = "import socket, sys, time; s = socket.create_server(('127.0.0.1', int(sys.argv[1]))); "


@pytest.fixture(autouse=True)
def run_dir(monkeypatch, tmp_path):
    monkeypatch.setattr(serve_mcp, "RUN_DIR", tmp_path)
    monkeypatch.setattr(serve_mcp, "COMMAND", [sys.executable, "-c", LISTENER + "time.sleep(60)"])

    async def answered(_port):
        return None

    monkeypatch.setattr(serve_mcp, "first_search", answered)
    yield tmp_path
    serve_mcp.stop()


@pytest.fixture
def port() -> int:
    with socket.socket() as free:
        free.bind(("127.0.0.1", 0))
        return free.getsockname()[1]


def test_start_replaces_its_own_server_and_stop_ends_it(port):
    serve_mcp.start(port)
    first = serve_mcp.running()
    serve_mcp.start(port)
    second = serve_mcp.running()
    assert first and second and first != second
    assert serve_mcp.started_at(first) == ""
    assert serve_mcp.stop()
    assert serve_mcp.running() is None and not serve_mcp.port_taken(port)
    assert not serve_mcp.stop()


def test_a_port_held_by_another_program_is_left_alone(port):
    with socket.create_server(("127.0.0.1", port)):
        with pytest.raises(SystemExit, match="nothing was touched"):
            serve_mcp.start(port)
        assert serve_mcp.port_taken(port)
    assert serve_mcp.running() is None


def test_a_reused_pid_is_never_stopped(run_dir):
    other = subprocess.Popen(SLEEPER)
    try:
        record = {"pid": other.pid, "started": "Thu Jan  1 00:00:00 2026", "port": 1}
        (run_dir / "server.json").write_text(json.dumps(record))
        assert not serve_mcp.stop()
        assert other.poll() is None
    finally:
        other.kill()
        other.wait()


def test_a_server_that_fails_to_start_shows_its_log(monkeypatch, port):
    monkeypatch.setattr(
        serve_mcp, "COMMAND", [sys.executable, "-c", "raise SystemExit('no index')"]
    )
    with pytest.raises(SystemExit, match="no index"):
        serve_mcp.start(port)
    assert serve_mcp.running() is None


def test_a_server_that_never_answers_is_not_left_behind(monkeypatch, port):
    async def refused(_port):
        raise RuntimeError("no answer")

    monkeypatch.setattr(serve_mcp, "first_search", refused)
    with pytest.raises(SystemExit, match="no answer"):
        serve_mcp.start(port)
    assert serve_mcp.running() is None and not serve_mcp.port_taken(port)


def test_a_server_deaf_to_sigterm_is_killed(monkeypatch, port):
    deaf = "import signal; signal.signal(signal.SIGTERM, signal.SIG_IGN); "
    monkeypatch.setattr(serve_mcp, "STOP_SECONDS", 0.3)
    monkeypatch.setattr(
        serve_mcp, "COMMAND", [sys.executable, "-c", deaf + LISTENER + "time.sleep(60)"]
    )
    serve_mcp.start(port)
    assert serve_mcp.stop() and not serve_mcp.port_taken(port)

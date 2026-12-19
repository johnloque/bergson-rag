"""Keep one MCP server running in the background, shared by every Claude Code session.

Usage: make mcp, make mcp-stop (or: uv run --group mcp python -m scripts.serve_mcp start|stop)

The models take 6.3 GB: one server for all sessions instead of one copy each. `start` replaces the
server it started before, which would see neither new code nor a rebuilt index, and returns once a
real search has answered. Only the process recorded in data/mcp/server.json is ever stopped.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUN_DIR = ROOT / "data" / "mcp"
PORT = 8200
COMMAND = [sys.executable, "-m", "src.mcp_server.main", "--http", "--port"]
READY_SECONDS = 300  # the first run may download the models
STOP_SECONDS = 10


def started_at(pid: int) -> str:
    """Start time of a process, empty if it has ended: tells a reused pid from ours."""
    ps = subprocess.run(
        ["ps", "-o", "stat=,lstart=", "-p", str(pid)],
        capture_output=True,
        text=True,
        env={**os.environ, "LC_ALL": "C"},
    )
    state, _, began = ps.stdout.strip().partition(" ")
    return "" if state.startswith("Z") else began.strip()  # Z: ended, not yet reaped


def running() -> int | None:
    """Pid of the server started by this script, if it still runs."""
    try:
        record = json.loads((RUN_DIR / "server.json").read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return None
    alive = record["started"] and started_at(record["pid"]) == record["started"]
    return record["pid"] if alive else None


def stop() -> bool:
    """Stop the server started by this script; False if there was none."""
    pid = running()
    if pid is not None:
        os.kill(pid, signal.SIGTERM)
        deadline = time.monotonic() + STOP_SECONDS
        while running() is not None:
            if time.monotonic() > deadline:  # a client holding its connection open
                os.kill(pid, signal.SIGKILL)
                deadline = float("inf")
            time.sleep(0.1)
    (RUN_DIR / "server.json").unlink(missing_ok=True)
    return pid is not None


def port_taken(port: int) -> bool:
    with socket.socket() as probe:
        return probe.connect_ex(("127.0.0.1", port)) == 0


def launch(port: int) -> subprocess.Popen:
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    with (RUN_DIR / "server.log").open("w", encoding="utf-8") as log:
        process = subprocess.Popen(
            [*COMMAND, str(port)],
            cwd=ROOT,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
            start_new_session=True,  # outlives the terminal
        )
    record = {"pid": process.pid, "started": started_at(process.pid), "port": port}
    (RUN_DIR / "server.json").write_text(json.dumps(record), encoding="utf-8")
    return process


async def first_search(port: int) -> None:
    from mcp import Client

    async with Client(f"http://127.0.0.1:{port}/mcp") as client:
        result = await client.call_tool("search", {"queries": [{"query": "la durée"}], "k": 1})
    if result.is_error:
        raise RuntimeError(result.content[0].text)


def start(port: int) -> None:
    if stop():
        print("Stopped the previous server.")
    if port_taken(port):
        sys.exit(f"Port {port} is held by a program make mcp did not start: nothing was touched.")
    began = time.monotonic()
    process = launch(port)
    try:
        while not port_taken(port):
            if process.poll() is not None:
                raise RuntimeError("the server stopped while starting")
            if time.monotonic() - began > READY_SECONDS:
                raise RuntimeError("the server never opened its port")
            time.sleep(0.2)
        asyncio.run(asyncio.wait_for(first_search(port), READY_SECONDS))
    except BaseException as error:  # no half-started server left behind, Ctrl-C included
        stop()
        tail = (RUN_DIR / "server.log").read_text(encoding="utf-8").splitlines()[-15:]
        sys.exit("\n".join([*tail, f"FAIL: {error!r}. Full log: {RUN_DIR / 'server.log'}"]))
    print(
        f"Ready in {time.monotonic() - began:.0f} s at http://127.0.0.1:{port}/mcp "
        f"(pid {process.pid}). make mcp-stop frees its 6 GB."
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["start", "stop"])
    parser.add_argument("--port", type=int, default=PORT)
    args = parser.parse_args()
    if args.action == "start":
        start(args.port)
    else:
        print("Stopped." if stop() else "No server started by make mcp is running.")


if __name__ == "__main__":
    main()

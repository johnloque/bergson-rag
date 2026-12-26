"""Runs a command that must not outlive the API: `python guard.py <lifeline> <record> <command...>`.

Claude Code goes on to the end of its inquiry when the program that started it is killed, and an
inquiry costs. The API holds the other end of `lifeline`, a pipe nobody writes to: when the API
stops, however it does, the pipe closes and the command is ended with everything it started.

`record` names the processes while they run, for `sweep`: should this guard be killed too, the next
API ends what is left. Standard library only: this file is run by its path.
"""

from __future__ import annotations

import json
import os
import select
import signal
import subprocess
import sys
import time
from pathlib import Path

GRACE_SECONDS = 3
POLL_SECONDS = 0.1


def started_at(pid: int) -> str:
    """Start time of a process, empty if it has ended: tells a reused pid from ours."""
    ps = subprocess.run(
        ["ps", "-o", "stat=,lstart=", "-p", str(pid)],
        capture_output=True,
        text=True,
        env={**os.environ, "LC_ALL": "C"},
    )
    state, _, began = ps.stdout.strip().partition(" ")
    return "" if state.startswith("Z") else began.strip()


def _signal(group: int, number: int) -> None:
    try:
        os.killpg(group, number)
    except (ProcessLookupError, PermissionError):  # macOS says the latter of a group of zombies
        pass


def sweep(folder: Path) -> list[int]:
    """Ends the commands whose guard is dead, and says which. Another API may be using the same
    folder: what still has its guard is left alone."""
    ended = []
    for record in folder.glob("*.process.json"):
        try:
            kept = json.loads(record.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if started_at(kept["guard"]) == kept["guard_started"] != "":
            continue
        if started_at(kept["pid"]) == kept["started"] != "":
            _signal(kept["pid"], signal.SIGKILL)
            ended.append(kept["pid"])
        record.unlink(missing_ok=True)
    return ended


def main() -> int:
    lifeline, record, command = int(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:]
    asked: list[int] = []
    signal.signal(signal.SIGTERM, lambda number, _: asked.append(number))
    child = subprocess.Popen(command, start_new_session=True)
    # The pipes are the command's: the API must see them close when it ends
    os.close(0)
    os.close(1)
    names = {"guard": os.getpid(), "guard_started": started_at(os.getpid())}
    names |= {"pid": child.pid, "started": started_at(child.pid)}
    record.write_text(json.dumps(names), encoding="utf-8")
    try:
        while child.poll() is None and not asked:
            if select.select([lifeline], [], [], POLL_SECONDS)[0]:
                break
        if child.poll() is None:
            _signal(child.pid, signal.SIGTERM)
            deadline = time.monotonic() + GRACE_SECONDS
            while child.poll() is None and time.monotonic() < deadline:
                time.sleep(POLL_SECONDS)
        _signal(child.pid, signal.SIGKILL)  # what is left of its group
        return child.wait()
    finally:
        record.unlink(missing_ok=True)


if __name__ == "__main__":
    sys.exit(main())

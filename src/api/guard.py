"""Runs a command that must not outlive the API: `python guard.py <lifeline> <record> <command...>`.

Claude Code goes on to the end of its inquiry when the program that started it is killed, and an
inquiry costs. The API holds the other end of `lifeline`, a pipe nobody writes to: when the API
stops, however it does, the pipe closes and the command is ended with everything it started.

Should this guard be killed too, Windows ends the command by itself: guard and command are in a job
that the system closes with the guard. Elsewhere `record` names the processes while they run, and
the next API ends what is left (`sweep`). Standard library only: this file is run by its path.
"""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

GRACE_SECONDS = 3
POLL_SECONDS = 0.1
WINDOWS = sys.platform == "win32"

if WINDOWS:
    import ctypes
    import msvcrt
    from ctypes import wintypes

    _kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    _kernel.OpenProcess.restype = wintypes.HANDLE
    _kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    _kernel.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    _kernel.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
    _kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    _kernel.CreateJobObjectW.restype = wintypes.HANDLE
    _kernel.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    _kernel.SetInformationJobObject.argtypes = [
        wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD,
    ]  # fmt: skip
    _kernel.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    _kernel.GetCurrentProcess.restype = wintypes.HANDLE
    QUERY_LIMITED_INFORMATION = 0x1000
    STILL_ACTIVE = 259
    EXTENDED_LIMITS = 9
    KILL_ON_JOB_CLOSE = 0x2000

    class _Limits(ctypes.Structure):
        """JOBOBJECT_EXTENDED_LIMIT_INFORMATION: only the flags are set."""

        _fields_ = [
            ("times", ctypes.c_int64 * 2),
            ("flags", wintypes.DWORD),
            ("sizes", ctypes.c_size_t * 2),
            ("processes", wintypes.DWORD),
            ("affinity", ctypes.c_size_t),
            ("classes", wintypes.DWORD * 2),
            ("io", ctypes.c_uint64 * 6),
            ("memory", ctypes.c_size_t * 4),
        ]


def _started_at_windows(pid: int) -> str:
    handle = _kernel.OpenProcess(QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return ""
    try:
        code, times = wintypes.DWORD(), [wintypes.FILETIME() for _ in range(4)]
        # An ended process can still be opened while somebody holds it
        if not _kernel.GetExitCodeProcess(handle, code) or code.value != STILL_ACTIVE:
            return ""
        if not _kernel.GetProcessTimes(handle, *times):
            return ""
        return str(times[0].dwHighDateTime << 32 | times[0].dwLowDateTime)
    finally:
        _kernel.CloseHandle(handle)


def started_at(pid: int) -> str:
    """Start time of a process, empty if it has ended: tells a reused pid from ours."""
    if WINDOWS:
        return _started_at_windows(pid)
    ps = subprocess.run(
        ["ps", "-o", "stat=,lstart=", "-p", str(pid)],
        capture_output=True,
        text=True,
        env={**os.environ, "LC_ALL": "C"},
    )
    state, _, began = ps.stdout.strip().partition(" ")
    return "" if state.startswith("Z") else began.strip()  # Z: ended, not yet reaped


def end(pid: int, by_force: bool = False) -> None:
    """Ends one process. Windows only knows how to do it by force."""
    try:
        os.kill(pid, signal.SIGKILL if by_force and not WINDOWS else signal.SIGTERM)
    except (ProcessLookupError, PermissionError):  # Windows says the latter of an ended process
        pass


def _signal_group(group: int, number: int) -> None:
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
            if WINDOWS:
                end(kept["pid"])
            else:
                _signal_group(kept["pid"], signal.SIGKILL)
            ended.append(kept["pid"])
        record.unlink(missing_ok=True)
    return ended


def _die_together() -> None:
    """Puts this process, and so all it starts, in a job that Windows ends when this process does.
    The handle is never closed: the system does it, whatever the way this process ends."""
    job = _kernel.CreateJobObjectW(None, None)
    limits = _Limits(flags=KILL_ON_JOB_CLOSE)
    if not (
        job
        and _kernel.SetInformationJobObject(
            job, EXTENDED_LIMITS, ctypes.byref(limits), ctypes.sizeof(limits)
        )
        and _kernel.AssignProcessToJobObject(job, _kernel.GetCurrentProcess())
    ):
        # Nothing is started that could not be ended
        raise ctypes.WinError(ctypes.get_last_error())


def background_options() -> dict:
    """What subprocess needs for a server that outlives the terminal it is started from."""
    if not WINDOWS:
        return {"start_new_session": True}
    return {"creationflags": subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP}


def launch_options(read_end: int) -> dict:
    """What subprocess needs to hand `read_end`, and nothing else, to a guard started apart."""
    if not WINDOWS:
        return {"pass_fds": (read_end,), "start_new_session": True}
    handle = msvcrt.get_osfhandle(read_end)
    os.set_handle_inheritable(handle, True)
    return {
        "startupinfo": subprocess.STARTUPINFO(lpAttributeList={"handle_list": [handle]}),
        "creationflags": subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP,
    }


def command(read_end: int, record: Path, *guarded: str) -> list[str]:
    """The command line of a guard. On Windows the python of a virtual environment only starts
    another one: the guard, which needs no library, is run by the real one."""
    python = getattr(sys, "_base_executable", sys.executable) if WINDOWS else sys.executable
    lifeline = msvcrt.get_osfhandle(read_end) if WINDOWS else read_end
    return [python, __file__, str(lifeline), str(record), *guarded]


def main() -> int:
    lifeline, record, guarded = int(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:]
    ending = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: ending.set())
    if WINDOWS:
        _die_together()
        lifeline = msvcrt.open_osfhandle(lifeline, os.O_RDONLY)
        apart = {"creationflags": subprocess.CREATE_NO_WINDOW}
    else:
        apart = {"start_new_session": True}

    def watch() -> None:
        try:
            os.read(lifeline, 1)  # answers only when the API is gone, with nothing
        finally:
            ending.set()

    threading.Thread(target=watch, daemon=True).start()
    child = subprocess.Popen(guarded, stdin=0, stdout=1, stderr=2, **apart)
    # The pipes are the command's: the API must see them close when it ends
    os.close(0)
    os.close(1)
    names = {"guard": os.getpid(), "guard_started": started_at(os.getpid())}
    names |= {"pid": child.pid, "started": started_at(child.pid)}
    record.write_text(json.dumps(names), encoding="utf-8")
    try:
        while child.poll() is None and not ending.wait(POLL_SECONDS):
            pass
        if WINDOWS:
            child.kill()  # what it started ends with this process
            return child.wait()
        if child.poll() is None:
            _signal_group(child.pid, signal.SIGTERM)
            deadline = time.monotonic() + GRACE_SECONDS
            while child.poll() is None and time.monotonic() < deadline:
                time.sleep(POLL_SECONDS)
        _signal_group(child.pid, signal.SIGKILL)  # what is left of its group
        return child.wait()
    finally:
        record.unlink(missing_ok=True)


if __name__ == "__main__":
    sys.exit(main())

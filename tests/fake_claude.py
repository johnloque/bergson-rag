#!/usr/bin/env python3
"""A stand-in for `claude -p` that costs nothing: it plays the events of a file, as the installed
Claude Code (2.1.358) streams them. Seen with the real one against a local model server: a message
sent during a turn is read, and echoed, once the calls in progress have answered; one sent later
opens the next turn; an interrupt ends the turn with a result.

`FAKE_CLAUDE` names a JSON file: `first`, the events of a new session, or `transcript`, those of a
recorded one; `resumed`, those of a session taken up again; `speed`; `servers`, the state of the MCP
server; `log`, where the command line and what it was told are written. To try the page by hand:
`BERGSON_CLAUDE=tests/fake_claude.py`, with a session of data/harness/sessions as the file.
"""

import json
import os
import queue
import sys
import threading
import time
from datetime import datetime

if sys.argv[1:] == ["auth", "status"]:
    sys.exit(0)
# As the real one does; Windows would otherwise read and write in its own old encoding
for stream in (sys.stdin, sys.stdout):
    stream.reconfigure(encoding="utf-8")
PIECES = 20
play = json.load(open(os.environ["FAKE_CLAUDE"], encoding="utf-8"))
speed = float(os.environ.get("FAKE_CLAUDE_SPEED") or play.get("speed", 1))
told: queue.Queue = queue.Queue()
waiting: list[dict] = []
turns = 0


def note(what: object) -> None:
    if "log" in play:
        with open(play["log"], "a", encoding="utf-8") as log:
            log.write(json.dumps(what) + "\n")


def out(event: dict) -> None:
    print(json.dumps(event), flush=True)


def listen() -> None:
    for line in sys.stdin:
        note(json.loads(line))
        told.put(json.loads(line))
    told.put(None)


class Interrupted(Exception):
    pass


def pause(seconds: float) -> None:
    """Waits, hearing what is said meanwhile."""
    until = time.monotonic() + seconds / speed
    while True:
        try:
            message = told.get(timeout=max(until - time.monotonic(), 0.0001))
        except queue.Empty:
            return
        if message is None:  # the caller closed the input: the turn goes on, as the real one's
            continue
        if message["type"] == "control_request":
            raise Interrupted
        waiting.append(message)


def echo(message: dict) -> None:
    out({**message, "isReplay": True})


def piece(**event: object) -> None:
    out({"type": "stream_event", "event": event})


def block(content: dict, seconds: float) -> None:
    """One block, in pieces, over the time it took."""
    piece(type="content_block_start", index=0, content_block={**content, "input": {}, "text": ""})
    if content["type"] == "tool_use":
        whole, kind, field = json.dumps(content["input"]), "input_json_delta", "partial_json"
    else:
        whole, kind, field = content.get("text", ""), "text_delta", "text"
    size = len(whole) // PIECES + 1
    cut = [whole[at : at + size] for at in range(0, len(whole), size)]
    for part in cut:
        pause(seconds / len(cut))
        piece(type="content_block_delta", index=0, delta={"type": kind, field: part})
    piece(type="content_block_stop", index=0)


def turn(events: list[dict]) -> None:
    global turns
    turns += 1
    before = None
    end = {"subtype": "success", "is_error": False, **play.get("result", {})}
    try:
        for event in events:
            if event["type"] not in ("assistant", "user"):
                continue
            at = datetime.fromisoformat(event["timestamp"])
            seconds, before = (at - (before or at)).total_seconds(), at
            for content in event["message"]["content"]:
                if event["type"] == "user" or content["type"] == "thinking":
                    pause(seconds)
                else:
                    block(content, seconds)
            out(event)
            while event["type"] == "user" and waiting:
                echo(waiting.pop(0))
    except Interrupted:
        end = {"subtype": "error_during_execution", "is_error": True}
        waiting.clear()
    out({"type": "result", "total_cost_usd": round(0.01 * turns, 2), **end})


note(sys.argv[1:])
threading.Thread(target=listen, daemon=True).start()
asked = told.get()
server = {"name": "bergson", "status": play.get("servers", "connected")}
out({"type": "system", "subtype": "init", "mcp_servers": [server], "apiKeySource": "none"})
echo(asked)
turn(play.get("resumed", []) if "--resume" in sys.argv else play.get("first") or play["transcript"])
while True:
    message = waiting.pop(0) if waiting else told.get()
    if message is None:
        break
    if message["type"] == "user":
        echo(message)
        turn(play.get("resumed", []))

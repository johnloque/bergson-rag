"""Try an installation from one end to the other, without calling Claude: nothing is spent.

Usage, in a fresh copy, after `uv run bergson.py installer`:
  installation/env/bin/python -m scripts.try_installation
  (on Windows: installation/env/Scripts/python)

An inquiry is written in advance with the real tools (four searches at once, quotes, answer), then
tests/fake_claude.py plays it in the chat, in place of Claude Code. Checked: the page, the answer,
the passages it cites, the tree, a port already taken, what is open to the network, and that the
inquiry ends when the tool is stopped or killed. Everything stays in the installation, conversations
included: never run it in one that serves (refused if it holds a conversation).
"""

from __future__ import annotations

import asyncio
import json
import os
import socket
import subprocess
import sys
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
from mcp import Client

import bergson
from src.api import guard

ROOT = Path(__file__).resolve().parents[1]
FAKE = ROOT / "tests" / "fake_claude.py"
PLAY = bergson.HOME / "essai.json"
QUESTION = "Que montre l'image du morceau de sucre ?"
QUERIES = [
    "il faut que j'attende que le sucre fonde",
    "la durée du philosophe et le temps du physicien",
    "le comique et le mécanique plaqué sur du vivant",
    "la perception et le souvenir pur",
]


def done(text: str) -> None:
    print(f"  ok  {text}", flush=True)


def ask(condition: object, text: str) -> None:
    if not condition:
        raise SystemExit(f"ÉCHEC : {text}")
    done(text)


class Recorder:
    """Calls the real tools and keeps what Claude Code would have streamed."""

    def __init__(self, client: Client) -> None:
        self.client, self.events = client, []
        self.clock = datetime(2026, 1, 1, tzinfo=UTC)

    def add(self, role: str, block: dict) -> None:
        self.clock += timedelta(seconds=0.5)
        stamp, content = self.clock.isoformat(), {"content": [block]}
        self.events.append({"type": role, "timestamp": stamp, "message": content})

    async def call(self, tool: str, **given) -> dict:
        id = f"toolu_{len(self.events)}"
        self.add(
            "assistant",
            {"type": "tool_use", "id": id, "name": f"mcp__bergson__{tool}", "input": given},
        )
        result = await self.client.call_tool(tool, given)
        if result.is_error:
            raise RuntimeError(f"{tool} : {result.content[0].text}")
        text = json.dumps(result.structured_content)
        self.add("user", {"type": "tool_result", "tool_use_id": id, "content": text})
        return result.structured_content


async def inquiry(url: str) -> tuple[list[dict], str, str, float]:
    async with Client(url) as client:
        tools = Recorder(client)
        opened = await tools.call(
            "write_trace", question=QUESTION, types=[1], agent="essai", hypothesis="L'attente."
        )
        trace = opened["trace_id"]
        began = time.perf_counter()
        found = await tools.call(
            "search",
            trace_id=trace,
            k=2,
            queries=[{"query": q, "question_id": "q0"} for q in QUERIES],
        )
        took = time.perf_counter() - began
        first, *others = found["passages"]
        quote = {"passage": first["passage_id"], "quote": " ".join(first["text"].split()[:8])}
        check = {
            "id": "q1", "parent": "q0", "kind": "counter_check",
            "text": "Ailleurs, le temps se compte-t-il sans attente ?", "hypothesis": "Oui.",
        }  # fmt: skip
        await tools.call(
            "write_trace",
            trace_id=trace,
            questions=[check],
            moves=[
                {
                    "id": "m1", "kind": "astonishment", "note": "Il faut attendre.",
                    "rests_on": [quote],
                    "verdicts": [{"question": "q0", "verdict": "confirmed"}],
                },
                {"id": "m2", "kind": "raises", "note": "Et sinon ?", "creates": "q1",
                 "rests_on": ["m1"]},
            ],
        )  # fmt: skip
        again = [{"query": "le temps des horloges", "question_id": "q1"}]
        more = await tools.call("search", trace_id=trace, k=2, queries=again)
        aside = [p["passage_id"] for p in [*others, *more["passages"]]]
        aside = [p for p in dict.fromkeys(aside) if p != quote["passage"]]
        await tools.call(
            "write_trace",
            trace_id=trace,
            moves=[
                {"id": "m3", "kind": "answers", "question": "q1", "note": "Oui.",
                 "rests_on": ["m1"], "verdicts": [{"question": "q1", "verdict": "open"}]},
                {"id": "m4", "kind": "answers", "question": "q0", "note": "L'attente.",
                 "rests_on": ["m1", "m3"]},
                *(
                    {"id": f"m{5 + at}", "kind": "sets_aside", "note": "Autre sujet.",
                     "passages": aside[at : at + 5]}
                    for at in range(0, len(aside), 5)
                ),
            ],
        )  # fmt: skip
        await tools.call(
            "write_trace", trace_id=trace, stop={"reason": "natural", "note": "Tout est lu."}
        )
        page = f"L'attente est vécue : « {quote['quote']} » [{quote['passage']}]."
        await tools.call(
            "write_trace",
            trace_id=trace,
            answer={"passages": [quote["passage"]], "parts": [{"text": page}]},
        )
        tools.add("assistant", {"type": "text", "text": page})
        return tools.events, trace, quote["passage"], took


def launch() -> httpx.Client:
    """As the reader does, but for the browser."""
    command = ["uv", "run", "bergson.py", "lancer", "--sans-navigateur"]
    if subprocess.run(command, cwd=ROOT).returncode:
        raise SystemExit("ÉCHEC : l'outil ne se lance pas")
    return httpx.Client(base_url=bergson.state()["address"], timeout=60, trust_env=False)


def message(text: str) -> dict:
    parts = [{"type": "text", "text": text}]
    return {
        "commands": [
            {"type": "add-message", "message": {"id": "u1", "role": "user", "parts": parts}}
        ]
    }


def play(events: list[dict], speed: float) -> None:
    PLAY.write_text(json.dumps({"first": events, "speed": speed}), encoding="utf-8")


def running(folder: Path) -> list[dict]:
    """The inquiries in progress: guard and command."""
    kept = []
    for record in folder.glob("*.process.json"):
        try:
            kept.append(json.loads(record.read_text(encoding="utf-8")))
        except (OSError, json.JSONDecodeError):
            pass
    return kept


def waited(condition, seconds: float = 15) -> bool:
    deadline = time.monotonic() + seconds
    while not condition():
        if time.monotonic() > deadline:
            return False
        time.sleep(0.1)
    return True


def main() -> None:
    folder = Path(os.environ.get("BERGSON_CHAT_FOLDER", "~/.bergson-rag/chat")).expanduser()
    if running(folder):
        raise SystemExit("Une enquête est en cours sur cet ordinateur : rien n'a été fait.")
    os.environ |= {"BERGSON_CLAUDE": str(FAKE), "FAKE_CLAUDE": str(PLAY)}

    api = launch()
    ask(api.base_url.port == bergson.PAGE_PORT, "l'outil a son adresse habituelle")
    ask('<div id="root">' in api.get("/").text, "la page est servie à cette adresse")
    if api.get("/conversations").json()["conversations"]:
        raise SystemExit("Cette installation contient des conversations : rien n'a été fait.")
    ask(api.get("/chat").json()["problem"] is None, "l'outil est prêt à répondre")
    events, trace, passage, took = asyncio.run(inquiry(bergson.state()["search"]))
    done(f"quatre recherches groupées : {took:.0f} s")

    play(events, speed=20)
    thread = api.post("/chat", json=message(QUESTION)).raise_for_status().json()["conversation_id"]
    ask(waited(lambda: not api.get(f"/chat/{thread}").json()["running"], 60), "l'enquête finit")
    answer = api.get(f"/chat/{thread}").json()["state"]["messages"][-1]
    ask(answer["status"] == "complete" and answer["trace_id"] == trace, "la réponse est complète")
    ask(f"[{passage}]" in json.dumps(answer, ensure_ascii=False), "elle cite son passage")
    tree = api.get(f"/traces/{trace}").json()
    ask(tree["passages_available"] and tree["passages"][passage], "l'arbre a ses passages")
    read = api.get(f"/traces/{trace}/passages/{passage}").json()
    ask(read["text"] and read["marks"], "le passage s'ouvre, sa citation repérée")
    ask(api.get("/lexicon/uses", params={"term": "durée"}).status_code == 200, "un mot s'analyse")

    def begin() -> dict:
        play(events, speed=0.01)
        api.post("/chat", json=message(QUESTION)).raise_for_status()
        ask(waited(lambda: running(folder)), "une autre enquête est en cours")
        return running(folder)[0]

    def over(names: dict) -> bool:
        return not guard.started_at(names["pid"]) and not guard.started_at(names["guard"])

    names = begin()
    guard.end(bergson.state()["programs"]["page"]["pid"], by_force=True)
    ask(waited(lambda: over(names)), "elle s'arrête quand la page est tuée")
    api = launch()
    names = begin()
    subprocess.run(["uv", "run", "bergson.py", "arreter"], cwd=ROOT, check=True)
    ask(waited(lambda: over(names)), "elle s'arrête quand on arrête l'outil")
    ask(not bergson.state(), "rien ne reste lancé")

    with socket.create_server(("127.0.0.1", bergson.PAGE_PORT)):
        api = launch()
        ask(api.base_url.port != bergson.PAGE_PORT, "un port déjà pris ne bloque pas")
        ask(len(api.get("/conversations").json()["conversations"]) == 3, "tout est retrouvé")
        outside = own_address()
        open_ports = [int(u.rsplit(":", 1)[1].split("/")[0]) for u in addresses(api)]
        for port in open_ports:
            with socket.socket() as probe:
                probe.settimeout(2)
                closed = probe.connect_ex((outside, port)) != 0
            ask(closed, f"le port {port} est fermé au réseau")
    bergson.stop_all()
    print("\nTout est en ordre.")


def addresses(api: httpx.Client) -> list[str]:
    return [str(api.base_url).rstrip("/"), bergson.state()["search"], bergson.state()["index"]]


def own_address() -> str:
    """The address of this computer on its network; nothing is sent."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        probe.connect(("192.0.2.1", 9))
        return probe.getsockname()[0]


if __name__ == "__main__":
    try:
        main()
    except BaseException:
        for log in sorted(bergson.LOGS.glob("*.log")):
            print(f"--- {log.name}\n" + log.read_text(encoding="utf-8", errors="replace")[-2500:])
        raise
    finally:
        bergson.stop_all()
        sys.stdout.flush()

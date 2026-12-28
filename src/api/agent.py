"""The user's own Claude Code, run for one message of the chat (dec-two-generation-backends).

`claude -p` as installed and signed in: this module never reads a credential. Its only tools are
those of the bergson MCP server and the one that opens the dissect skill. `sorting.md`, in front of
it for the whole thread, says which messages call for that skill. It works in a folder outside the
repository, whose CLAUDE.md and skills are not for it. Its sessions are kept by Claude Code: a later
message finds the inquiry in its memory.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import shutil
import socket
import sys
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit

from src.api import guard

ROOT = Path(__file__).resolve().parents[2]
SORTING = Path(__file__).with_name("sorting.md")
SKILL = ROOT / ".claude" / "skills" / "dissect" / "SKILL.md"
# A line of the stream holds a whole tool answer: 67 kB seen, the default limit is 64.
LINE_LIMIT = 64 * 1024 * 1024
CLOSE_SECONDS = 3
# Claude Code gives up on a call after five minutes without an answer, unless the server's entry
# says otherwise: four searches at once may come near it on a slow computer without a graphics card.
TOOL_MS = 600_000
# Marks of a session of Claude Code this API may have been started from. The rest is the user's.
NOT_OURS = ("CLAUDECODE", "CLAUDE_PID", "CLAUDE_EFFORT")
NOT_OURS_PREFIXES = (
    "CLAUDE_CODE_CHILD_",
    "CLAUDE_CODE_ENTRYPOINT",
    "CLAUDE_CODE_EXECPATH",
    "CLAUDE_CODE_MESSAGING_",
    "CLAUDE_CODE_SESSION_",
    "CLAUDE_CODE_SSE_PORT",
    "CLAUDE_CODE_STARTER_",
)

log = logging.getLogger(__name__)


def _from(variable: str, default: str):
    return field(default_factory=lambda: os.environ.get(variable) or default)


@dataclass(frozen=True)
class ClaudeCode:
    """What the chat runs, read from the environment."""

    program: str = _from("BERGSON_CLAUDE", "claude")
    model: str = _from("BERGSON_CHAT_MODEL", "claude-opus-5-6")
    effort: str = _from("BERGSON_CHAT_EFFORT", "medium")
    # An estimate of Claude Code, checked between two turns: it may be passed by one of them.
    budget_usd: str = _from("BERGSON_CHAT_BUDGET_USD", "3")
    minutes: str = _from("BERGSON_CHAT_MINUTES", "20")
    mcp_url: str = _from("BERGSON_MCP_URL", "http://127.0.0.1:8200/mcp")
    folder: str = _from("BERGSON_CHAT_FOLDER", "~/.bergson-rag/chat")

    @property
    def home(self) -> Path:
        return Path(self.folder).expanduser()

    def launcher(self) -> list[str] | None:
        """How to start it, None if it is not here."""
        if self.program.endswith(".py"):  # the stand-in of the tests: Windows only runs an .exe
            return [sys.executable, self.program]
        found = shutil.which(self.program)
        return [found] if found else None

    def mcp_answers(self) -> bool:
        url = urlsplit(self.mcp_url)
        try:
            socket.create_connection((url.hostname, url.port or 80), timeout=1).close()
        except OSError:
            return False
        return True

    def problem(self) -> str | None:
        """What would keep an inquiry from starting, before anything is spent."""
        if self.launcher() is None:
            return "claude_missing"
        return None if self.mcp_answers() else "mcp_down"


class Agent:
    """One process of Claude Code, fed and read as it runs."""

    def __init__(self, settings: ClaudeCode, session: str) -> None:
        self.settings, self.session = settings, session
        self.process: asyncio.subprocess.Process | None = None
        self.lifeline: int | None = None

    def _command(self, resumed: bool) -> list[str]:
        server = {"type": "http", "url": self.settings.mcp_url, "timeout": TOOL_MS}
        return [
            *(self.settings.launcher() or [self.settings.program]), "-p",
            "--model", self.settings.model, "--effort", self.settings.effort,
            "--input-format", "stream-json", "--replay-user-messages",
            "--output-format", "stream-json", "--verbose", "--include-partial-messages",
            "--tools", "Skill",
            "--append-system-prompt", SORTING.read_text(encoding="utf-8"),
            "--strict-mcp-config", "--mcp-config", json.dumps({"mcpServers": {"bergson": server}}),
            "--allowedTools", "mcp__bergson", "Skill(dissect)",
            "--setting-sources", "project",
            "--max-budget-usd", self.settings.budget_usd,
            "--resume" if resumed else "--session-id", self.session,
        ]  # fmt: skip

    async def start(self, resumed: bool) -> None:
        home = self.settings.home
        skill = home / ".claude" / "skills" / "dissect" / "SKILL.md"
        skill.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(SKILL, skill)
        ours = {
            name: value
            for name, value in os.environ.items()
            if name not in NOT_OURS and not name.startswith(NOT_OURS_PREFIXES)
        }
        watched, self.lifeline = os.pipe()
        record = home / f"{self.session}.process.json"
        try:
            with (home / "stderr.log").open("a", encoding="utf-8") as errors:
                self.process = await asyncio.create_subprocess_exec(
                    *guard.command(watched, record, *self._command(resumed)),
                    stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=errors,
                    cwd=home, env=ours, limit=LINE_LIMIT, **guard.launch_options(watched),
                )  # fmt: skip
        except BaseException:
            self.kill()
            raise
        finally:
            os.close(watched)

    async def events(self) -> AsyncIterator[dict]:
        async for line in self.process.stdout:
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                log.warning("not an event of Claude Code: %r", line[:200])
                continue
            if isinstance(event, dict):
                yield event

    def _write(self, message: dict) -> None:
        # Once the process has ended there is nobody to tell, and its stream says so
        if not self.process.stdin.is_closing():
            self.process.stdin.write(json.dumps(message).encode() + b"\n")

    def say(self, text: str, uuid: str) -> None:
        """During a turn, the agent reads it when the calls in progress have answered."""
        content = {"role": "user", "content": text}
        self._write({"type": "user", "uuid": uuid, "message": content, "parent_tool_use_id": None})

    def interrupt(self) -> None:
        """Ends the turn cleanly: a result follows, with what was spent."""
        request = {"subtype": "interrupt", "cancel_queued": True}
        self._write({"type": "control_request", "request_id": "stop", "request": request})

    async def close(self) -> None:
        """Lets the process end by itself, its session written, and ends it if it does not."""
        self.process.stdin.close()
        try:
            await asyncio.wait_for(self.process.wait(), CLOSE_SECONDS)
        except TimeoutError:
            pass
        finally:
            self.kill()

    def kill(self) -> None:
        """Lets go of the process: its guard ends it, at once or after a few seconds."""
        if self.lifeline is not None:
            os.close(self.lifeline)
            self.lifeline = None

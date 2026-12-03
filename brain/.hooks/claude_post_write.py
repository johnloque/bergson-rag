#!/usr/bin/env -S uv run --quiet --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml"]
# ///
"""Claude Code PostToolUse hook: fast-check a memory file right after the agent writes it.

Reads the hook payload on stdin (JSON with tool_input.file_path). For a Markdown file inside this brain:
  - a generated file (INDEX/ROADMAP/BACKLOG) is regenerated and the agent is told not to edit it;
  - otherwise the fast check runs; on errors they are printed to stderr and the script exits 2 so that the
    agent sees them and fixes the file; when clean, the generated files are refreshed.
Hook payload and exit-code semantics follow Claude Code's documented behaviour at the time of writing and
should be verified against the current documentation.
"""

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
GENERATED = {"INDEX.md", "ROADMAP.md", "BACKLOG.md"}


def run(script: str, *extra: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(HERE / script), "--brain", str(ROOT), *extra],
        capture_output=True,
        text=True,
    )


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except Exception:  # noqa: BLE001
        return 0
    fp = (data.get("tool_input") or {}).get("file_path")
    if not fp:
        return 0
    p = Path(fp).resolve()
    try:
        rel = p.relative_to(ROOT)
    except ValueError:
        return 0
    if p.suffix != ".md" or rel.parts[0] in (".hooks", "deliverables"):
        return 0
    if len(rel.parts) == 1 and rel.name in GENERATED:
        run("generate.py")
        print(
            f"{rel} is generated: it was regenerated from the source files. Edit the notes, not this file.",
            file=sys.stderr,
        )
        return 2
    r = run("check.py", "--level", "fast", "--files", str(p))
    if r.returncode != 0:
        print(r.stdout, file=sys.stderr)
        return 2
    run("generate.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())

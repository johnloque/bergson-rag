#!/usr/bin/env python3
"""Claude Code Stop hook: ask the agent to update stale component docs.

Each theme folder of the project memory (brain/wiki/<theme>/) has a status
file, docs/components/<theme>.md. At the end of a turn, a theme is stale when
one of its notes has uncommitted changes and was written after the doc. The
hook then blocks the stop and asks the agent to update the doc, so the doc
follows the notes before any commit (the component-docs pre-commit hook is
the last line of defence).

Only uncommitted notes count: after a checkout, file times are arbitrary.
For a change with no effect on the doc, touching the doc clears the warning.
Skips when the payload says a stop hook is already active.
"""

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_component_docs import DOCS, NOTES, theme_of  # noqa: E402


def dirty_notes() -> list[Path]:
    out = subprocess.run(
        ["git", "status", "--porcelain", "--untracked-files=all", "--", str(NOTES)],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    # Porcelain lines: "XY path" or "XY old -> new"; deleted notes have no time to compare.
    paths = [Path(line[3:].split(" -> ")[-1]) for line in out.splitlines() if line]
    return [p for p in paths if p.suffix == ".md" and p.exists()]


def stale_themes() -> dict[str, list[Path]]:
    stale: dict[str, list[Path]] = {}
    for note in dirty_notes():
        theme = theme_of(note)
        if not theme:
            continue
        doc = DOCS / f"{theme}.md"
        if not doc.exists() or note.stat().st_mtime > doc.stat().st_mtime:
            stale.setdefault(theme, []).append(note)
    return stale


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except Exception:  # noqa: BLE001
        data = {}
    if data.get("stop_hook_active"):
        return 0
    try:
        stale = stale_themes()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return 0
    if not stale:
        return 0
    lines = []
    for theme, notes in sorted(stale.items()):
        doc = DOCS / f"{theme}.md"
        state = "older than" if doc.exists() else "missing for"
        lines.append(f"{doc} is {state} {', '.join(n.stem for n in notes)}")
    reason = (
        "Component docs are stale: "
        + "; ".join(lines)
        + ". Update each doc from its theme's notes (what is in place, limitations, what "
        "remains, open questions), as rule-component-docs-in-sync requires. If a change does "
        "not affect a doc, touch the doc instead."
    )
    print(json.dumps({"decision": "block", "reason": reason}))
    return 0


if __name__ == "__main__":
    sys.exit(main())

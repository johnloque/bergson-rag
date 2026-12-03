#!/usr/bin/env -S uv run --quiet --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml"]
# ///
"""List the Claude Code auto-memory entries of a project, as input for importing project knowledge into the brain.

Usage: import_memory.py [PROJECT_DIR] [--dir MEMORY_DIR] [--json]

Read-only. The auto-memory lives in ~/.claude/projects/<project path with every non-alphanumeric character
replaced by '-'>/memory/ (override with --dir). For each entry it prints the file, the auto-memory type, a
suggested route and the description:
  project    -> import   project knowledge: decision, experiment, limitation, question or rule notes
  reference  -> source   a pointer to an external resource: a source note
  feedback   -> review   import when it is about the project (a rule, a limitation, a procedure); keep it in the
                         auto-memory when it is about how to collaborate with the user
  user       -> keep     who the user is and how they work: stays in the auto-memory
The agent classifies each entry, the user validates, and only then are imported entries removed from the
auto-memory (files and MEMORY.md lines).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from brain_lib import split_frontmatter  # noqa: E402

ROUTE = {"project": "import", "reference": "source", "feedback": "review", "user": "keep"}
LINK_RE = re.compile(r"\[\[([^\]]+)\]\]")


def memory_dir(project: Path) -> Path:
    return (
        Path.home()
        / ".claude"
        / "projects"
        / re.sub(r"[^a-zA-Z0-9]", "-", str(project.resolve()))
        / "memory"
    )


def entries(mdir: Path) -> list[dict]:
    out = []
    for p in sorted(mdir.glob("*.md")):
        if p.name == "MEMORY.md":
            continue
        try:
            fm, body = split_frontmatter(p.read_text(encoding="utf-8"))
        except ValueError:
            fm, body = None, ""
        fm = fm or {}
        meta = fm.get("metadata") if isinstance(fm.get("metadata"), dict) else {}
        mtype = meta.get("type") or fm.get("type") or "unknown"
        out.append(
            {
                "file": p.name,
                "name": fm.get("name", p.stem),
                "type": mtype,
                "route": ROUTE.get(mtype, "review"),
                "description": fm.get("description", ""),
                "links": sorted(set(LINK_RE.findall(body))),
            }
        )
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("project", nargs="?", default=".")
    ap.add_argument("--dir")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    mdir = Path(args.dir) if args.dir else memory_dir(Path(args.project))
    if not mdir.is_dir():
        print(f"no auto-memory at {mdir}")
        return 0
    found = entries(mdir)
    if args.json:
        print(json.dumps({"dir": str(mdir), "entries": found}, indent=2, ensure_ascii=False))
        return 0
    print(f"{len(found)} entr{'y' if len(found) == 1 else 'ies'} in {mdir}")
    for e in found:
        links = f" (links: {', '.join(e['links'])})" if e["links"] else ""
        print(f"- {e['file']} [{e['type']} -> {e['route']}] {e['description']}{links}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

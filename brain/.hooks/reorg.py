#!/usr/bin/env -S uv run --quiet --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml"]
# ///
"""Help the agent reorganise thematic notes into folders, safely.

Usage:
  reorg.py suggest [--brain DIR]
      List clusters of root notes that share a brick entity (at least reorg.min_notes_per_theme notes).
      This is only a hint: the agent chooses and names the themes, and the user validates the plan.
  reorg.py apply PLAN.yaml [--apply] [--brain DIR]
      Validate a plan, show it (dry run), and with --apply move the files (git mv when possible),
      regenerate INDEX/ROADMAP/BACKLOG and run the full check.

Plan format:
  moves:
    - {id: dec-store-choice, to: retrieval}
    - {id: exp-dense-vs-spans, to: retrieval/dense}

Only notes under wiki/ can move (never registries, sources, tasks). References are by id, so nothing else changes.
Themes may be nested; a note lives in exactly one folder.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check  # noqa: E402
import generate  # noqa: E402
from brain_lib import RESERVED_WIKI_DIRS, Brain, find_brain  # noqa: E402


def suggest(b: Brain) -> int:
    need = b.schema.get("reorg", {}).get("min_notes_per_theme", 5)
    root_notes = [
        d
        for d in b.notes()
        if d.rel.parent.as_posix() == "wiki" and isinstance(d.fm.get("id"), str)
    ]
    by_brick: dict[str, list[str]] = defaultdict(list)
    for d in root_notes:
        for e in d.fm.get("entities") or []:
            if b.type_of(e) == "brick":
                by_brick[e].append(d.fm["id"])
    print(f"{len(root_notes)} note(s) at the wiki root; threshold {need} notes per theme")
    shown = False
    for brick, ids in sorted(by_brick.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        if len(ids) >= need:
            shown = True
            print(
                f"- {brick} ({b.entities[brick].get('name')}): {len(ids)} notes: {', '.join(sorted(ids))}"
            )
    if not shown:
        print("no cluster reaches the threshold; leave the notes at the root")
    return 0


def validate_plan(b: Brain, plan: dict) -> tuple[list[tuple[str, Path, Path]], list[str]]:
    moves, errors, seen = [], [], set()
    for item in plan.get("moves") or []:
        ident, to = item.get("id"), item.get("to", "")
        if ident in seen:
            errors.append(f"{ident}: listed twice")
            continue
        seen.add(ident)
        if ident not in b.ids or b.ids[ident][0] not in b.note_types:
            errors.append(f"{ident}: not a note id")
            continue
        p = Path(to)
        if (
            p.is_absolute()
            or any(part.startswith(".") for part in p.parts)
            or (p.parts and p.parts[0] in RESERVED_WIKI_DIRS)
        ):
            errors.append(f"{ident}: invalid destination '{to}'")
            continue
        src = b.root / b.ids[ident][2]
        dst = b.root / "wiki" / p / f"{ident}.md"
        if src == dst:
            continue
        if dst.exists():
            errors.append(f"{ident}: destination {dst.relative_to(b.root)} already exists")
            continue
        moves.append((ident, src, dst))
    return moves, errors


def in_git(root: Path) -> bool:
    try:
        return (
            subprocess.run(
                ["git", "-C", str(root), "rev-parse", "--is-inside-work-tree"],
                capture_output=True,
                text=True,
            ).returncode
            == 0
        )
    except FileNotFoundError:
        return False


def apply(b: Brain, plan_path: Path, do_apply: bool) -> int:
    plan = yaml.safe_load(plan_path.read_text(encoding="utf-8")) or {}
    moves, errors = validate_plan(b, plan)
    for e in errors:
        print(f"ERROR {e}")
    for _ident, src, dst in moves:
        print(
            f"{'MOVE' if do_apply else 'would move'} {src.relative_to(b.root)} -> {dst.relative_to(b.root)}"
        )
    if errors:
        print("plan rejected: nothing moved")
        return 1
    if not do_apply:
        print(
            f"dry run: {len(moves)} move(s); rerun with --apply after the user validated the plan"
        )
        return 0
    use_git = in_git(b.root)
    for _, src, dst in moves:
        dst.parent.mkdir(parents=True, exist_ok=True)
        if (
            use_git
            and subprocess.run(
                ["git", "-C", str(b.root), "mv", str(src), str(dst)], capture_output=True
            ).returncode
            == 0
        ):
            continue
        shutil.move(str(src), str(dst))
    for d in sorted((b.root / "wiki").rglob("*"), reverse=True):
        if d.is_dir() and not any(d.iterdir()) and d.name not in RESERVED_WIKI_DIRS:
            d.rmdir()
    nb = Brain(b.root)
    for name, text in generate.render_all(nb).items():
        (b.root / name).write_text(text, encoding="utf-8")
    issues = check.Checker(Brain(b.root)).run("full")
    errs = [i for i in issues if i.level == "ERROR"]
    for i in errs:
        print(i)
    print(f"moved {len(moves)} note(s); check: {len(errs)} error(s)")
    return 1 if errs else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--brain")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("suggest")
    a = sub.add_parser("apply")
    a.add_argument("plan")
    a.add_argument("--apply", action="store_true")
    args = ap.parse_args(argv)
    b = Brain(find_brain(args.brain))
    return suggest(b) if args.cmd == "suggest" else apply(b, Path(args.plan), args.apply)


if __name__ == "__main__":
    sys.exit(main())

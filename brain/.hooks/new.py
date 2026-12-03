#!/usr/bin/env -S uv run --quiet --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml"]
# ///
"""Create typed memory files from the schema, with valid ids and placeholders for what must be filled.

Usage:
  new.py note <type> --title T --summary S [--folder theme/sub] [--entities a,b] [--sources s1,s2] [--id slug]
  new.py source --title T --summary S --origin external|internal|user --kind K --access A
  new.py task --title T --summary S --priority p1 [--milestone ms-x] [--entities a,b]
  new.py entity <entity_type> --name N --summary S [--id slug]
  new.py journal --text "what changed" [--touched id1,id2]

Required fields that cannot be guessed are written as 'TODO' so that check.py flags them until they are filled.
Nothing is overwritten: an existing id gets a numeric suffix. Types and enum values are checked against SCHEMA.md
and referenced ids must exist before anything is written; INDEX/ROADMAP/BACKLOG are regenerated afterwards.
"""

from __future__ import annotations

import argparse
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate  # noqa: E402
from brain_lib import (  # noqa: E402
    RESERVED_WIKI_DIRS,
    Brain,
    dump_document,
    find_brain,
    slugify,
    split_frontmatter,
)

BODIES = {
    "decision": "\n## Context\n\n## Choice\n\n## Alternatives\n\n## Consequences\n",
    "experiment": "\n## Question\n\n## Protocol\n\n## Result\n",
    "limitation": "\n## Description\n\n## Impact\n",
    "question": "\n## Question\n\n## Default hypothesis\n",
    "rule": "\n## Statement\n\n## Rationale\n",
}


def unique_id(b: Brain, prefix: str, slug: str) -> str:
    base = f"{prefix}-{slug}"
    ident, n = base, 2
    while ident in b.ids:
        ident = f"{base}-{n}"
        n += 1
    return ident


def placeholder(spec: dict):
    kind = spec.get("kind", "str")
    if kind in ("list", "refs"):
        return []
    if kind == "bool":
        return False
    return "TODO"


def csv(value: str | None) -> list[str]:
    return [x.strip() for x in value.split(",") if x.strip()] if value else []


def require_ids(b: Brain, ids, category: str, label: str) -> None:
    """Refuse unknown ids, or ids of the wrong category (entity, source, or an entity type such as milestone)."""
    bad = []
    for ident in ids or []:
        t = b.type_of(ident)
        if t is None or (t != category and b.category(t) != category):
            bad.append(f"{ident} ({t or 'unknown'})")
    if bad:
        raise SystemExit(f"--{label}: expected existing {category} ids, got: {', '.join(bad)}")


def safe_folder(folder: str) -> Path:
    p = Path(folder)
    if not p.parts:
        return Path()
    if (
        p.is_absolute()
        or any(part.startswith(".") for part in p.parts)
        or p.parts[0] in RESERVED_WIKI_DIRS
    ):
        raise SystemExit(f"invalid theme folder: {folder}")
    return p


def create_note(
    root: Path,
    ntype: str,
    title: str,
    summary: str,
    folder: str = "",
    entities=None,
    sources=None,
    ident: str | None = None,
    today: dt.date | None = None,
) -> Path:
    b = Brain(root)
    if ntype not in b.note_types:
        raise SystemExit(f"unknown note type '{ntype}'; allowed: {list(b.note_types)}")
    spec = b.note_types[ntype]
    require_ids(b, entities, "entity", "entities")
    require_ids(b, sources, "source", "sources")
    today = today or dt.date.today()
    ident = ident or unique_id(b, spec["id_prefix"], slugify(title))
    fm = {
        "id": ident,
        "type": ntype,
        "title": title,
        "summary": summary,
        "status": spec["statuses"][0],
        "created": today,
        "updated": today,
        "verified": "unchecked",
        "entities": entities or [],
        "sources": sources or [],
    }
    for name, fspec in spec.get("fields", {}).items():
        if fspec.get("required") and name not in fm:
            fm[name] = placeholder(fspec)
    path = root / "wiki" / safe_folder(folder) / f"{ident}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        raise SystemExit(f"{path} already exists")
    path.write_text(dump_document(fm, BODIES.get(ntype, "\n")), encoding="utf-8")
    return path


def create_source(
    root: Path,
    title: str,
    summary: str,
    origin: str,
    kind: str,
    access: str,
    entities=None,
    today: dt.date | None = None,
) -> Path:
    b = Brain(root)
    require_ids(b, entities, "entity", "entities")
    today = today or dt.date.today()
    ident = unique_id(b, b.schema["source"]["id_prefix"], slugify(title))
    fm = {
        "id": ident,
        "type": "source",
        "title": title,
        "summary": summary,
        "origin": origin,
        "kind": kind,
        "access": access,
        "consulted_on": today,
        "entities": entities or [],
    }
    path = root / "wiki" / "sources" / f"{ident}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(dump_document(fm, "\n"), encoding="utf-8")
    return path


def create_task(
    root: Path,
    title: str,
    summary: str,
    priority: str,
    milestone: str | None = None,
    entities=None,
    today: dt.date | None = None,
) -> Path:
    b = Brain(root)
    today = today or dt.date.today()
    spec = b.schema["task"]
    require_ids(b, entities, "entity", "entities")
    require_ids(b, [milestone] if milestone else [], "milestone", "milestone")
    ident = unique_id(b, spec["id_prefix"], slugify(title))
    fm = {
        "id": ident,
        "type": "task",
        "title": title,
        "summary": summary,
        "status": "todo",
        "priority": priority,
        "created": today,
        "updated": today,
        "entities": entities or [],
    }
    if milestone:
        fm["milestone"] = [milestone]
        if milestone not in fm["entities"]:
            fm["entities"].append(milestone)
    path = root / "wiki" / "tasks" / f"{ident}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(dump_document(fm, "\n"), encoding="utf-8")
    return path


def create_entity(root: Path, etype: str, name: str, summary: str, ident: str | None = None) -> str:
    b = Brain(root)
    if etype not in b.entity_types:
        raise SystemExit(f"unknown entity type '{etype}'; allowed: {list(b.entity_types)}")
    spec = b.entity_types[etype]
    ident = ident or unique_id(b, spec["id_prefix"], slugify(name))
    if ident in b.ids:
        raise SystemExit(f"id '{ident}' already exists")
    entry = {"id": ident, "name": name, "summary": summary, "status": spec["statuses"][0]}
    for fname, fspec in spec.get("fields", {}).items():
        if fspec.get("required"):
            entry[fname] = placeholder(fspec)
    path = root / "wiki" / "registries" / f"{spec['registry']}.md"
    fm, body = (
        split_frontmatter(path.read_text(encoding="utf-8"))
        if path.exists()
        else ({"type": "registry", "entity_type": etype, "entities": []}, "\n")
    )
    fm.setdefault("entities", [])
    fm["entities"].append(entry)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(dump_document(fm, body), encoding="utf-8")
    return ident


def append_journal(root: Path, text: str, touched=None, today: dt.date | None = None) -> Path:
    """Append a bullet to today's journal file (created if absent) and merge the touched ids into its header."""
    today = today or dt.date.today()
    path = root / "journal" / f"{today:%Y}" / f"{today:%m}" / f"{today:%Y-%m-%d}.md"
    if path.exists():
        fm, body = split_frontmatter(path.read_text(encoding="utf-8"))
    else:
        fm, body = {"type": "journal", "date": today, "touched": []}, "\n"
    fm["touched"] = sorted(set(fm.get("touched") or []) | set(touched or []))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        dump_document(fm, body.rstrip("\n") + f"\n- {text.strip()}\n"), encoding="utf-8"
    )
    return path


def main(argv=None) -> int:
    pre = argparse.ArgumentParser(add_help=False)
    pre.add_argument("--brain")
    root = find_brain(pre.parse_known_args(argv)[0].brain)
    s = Brain(root).schema
    enum = lambda section, name: s[section]["fields"][name]["values"]  # noqa: E731

    ap = argparse.ArgumentParser()
    ap.add_argument("--brain")
    sub = ap.add_subparsers(dest="cmd", required=True)
    n = sub.add_parser("note")
    n.add_argument("type", choices=list(s["note_types"]))
    n.add_argument("--title", required=True)
    n.add_argument("--summary", required=True)
    n.add_argument("--folder", default="")
    n.add_argument("--entities")
    n.add_argument("--sources")
    n.add_argument("--id")
    so = sub.add_parser("source")
    so.add_argument("--title", required=True)
    so.add_argument("--summary", required=True)
    so.add_argument("--origin", required=True, choices=enum("source", "origin"))
    so.add_argument("--kind", required=True, choices=enum("source", "kind"))
    so.add_argument("--access", required=True)
    so.add_argument("--entities")
    t = sub.add_parser("task")
    t.add_argument("--title", required=True)
    t.add_argument("--summary", required=True)
    t.add_argument("--priority", default="p2", choices=enum("task", "priority"))
    t.add_argument("--milestone")
    t.add_argument("--entities")
    e = sub.add_parser("entity")
    e.add_argument("type", choices=list(s["entity_types"]))
    e.add_argument("--name", required=True)
    e.add_argument("--summary", required=True)
    e.add_argument("--id")
    j = sub.add_parser("journal")
    j.add_argument("--text", required=True)
    j.add_argument("--touched")
    args = ap.parse_args(argv)
    if args.cmd == "journal":
        print(append_journal(root, args.text, csv(args.touched)).relative_to(root))
        return 0
    if args.cmd == "note":
        out = create_note(
            root,
            args.type,
            args.title,
            args.summary,
            args.folder,
            csv(args.entities),
            csv(args.sources),
            args.id,
        ).relative_to(root)
    elif args.cmd == "source":
        out = create_source(
            root, args.title, args.summary, args.origin, args.kind, args.access, csv(args.entities)
        ).relative_to(root)
    elif args.cmd == "task":
        out = create_task(
            root, args.title, args.summary, args.priority, args.milestone, csv(args.entities)
        ).relative_to(root)
    else:
        out = create_entity(root, args.type, args.name, args.summary, args.id)
    # files written through Bash do not trigger the PostToolUse hook: refresh the generated files here
    for name, text in generate.render_all(Brain(root)).items():
        (root / name).write_text(text, encoding="utf-8")
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())

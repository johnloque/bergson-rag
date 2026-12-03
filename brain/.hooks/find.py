#!/usr/bin/env -S uv run --quiet --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml"]
# ///
"""Find memory items (notes, sources, tasks, entities) without loading INDEX.md or the wiki.

Usage: find.py [WORD ...] [--type T[,T]] [--status S[,S]] [--ref ID] [--folder F] [--body] [--limit N] [--brain DIR] [--json]

  WORD ...   every word must appear in the id, title (or name) or summary; case and accents are ignored
  --body     also search the note bodies
  --type     note types (decision, rule, ...), source, task, entity types (brick, milestone, ...) or the
             categories note and entity; comma-separated
  --status   comma-separated statuses
  --ref ID   items that reference ID in any field (entities, decides, supersedes, milestone, ...), plus ID itself
  --folder   notes under this theme folder of wiki/ (sub-folders included)
Results are sorted by type then id, one per line: id [type/status] summary (path).
"""

from __future__ import annotations

import argparse
import json
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from brain_lib import Brain, find_brain  # noqa: E402


def norm(text) -> str:
    return (
        unicodedata.normalize("NFKD", str(text or ""))
        .encode("ascii", "ignore")
        .decode("ascii")
        .lower()
    )


def refs_of(data: dict) -> set[str]:
    out: set[str] = set()
    for key, val in data.items():
        if key != "id" and isinstance(val, list):
            out.update(x for x in val if isinstance(x, str))
    return out


def items(b: Brain) -> list[dict]:
    out = []
    for ident, (typename, data, path) in b.ids.items():
        doc_body = ""
        if b.category(typename) != "entity":
            doc = next((d for d in b.docs if d.relstr == path), None)
            doc_body = doc.body if doc else ""
        out.append(
            {
                "id": ident,
                "type": typename,
                "category": b.category(typename),
                "status": data.get("status", ""),
                "title": data.get("title") or data.get("name") or "",
                "summary": data.get("summary", ""),
                "path": path,
                "refs": refs_of(data),
                "body": doc_body,
            }
        )
    return out


def search(
    b: Brain, words=(), types=(), statuses=(), ref=None, folder=None, body=False
) -> list[dict]:
    words = [norm(w) for w in words]
    folder = folder.strip("/") if folder else None
    found = []
    for it in items(b):
        if types and it["type"] not in types and it["category"] not in types:
            continue
        if statuses and it["status"] not in statuses:
            continue
        if ref and ref != it["id"] and ref not in it["refs"]:
            continue
        if folder and not (
            it["category"] == "note"
            and Path(it["path"]).parent.as_posix().startswith(f"wiki/{folder}")
        ):
            continue
        hay = norm(" ".join([it["id"], it["title"], it["summary"], it["body"] if body else ""]))
        if all(w in hay for w in words):
            found.append(it)
    return sorted(found, key=lambda it: (it["category"], it["type"], it["id"]))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("words", nargs="*")
    ap.add_argument("--type")
    ap.add_argument("--status")
    ap.add_argument("--ref")
    ap.add_argument("--folder")
    ap.add_argument("--body", action="store_true")
    ap.add_argument("--limit", type=int, default=30)
    ap.add_argument("--brain")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    split = lambda v: [x.strip() for x in v.split(",") if x.strip()] if v else []  # noqa: E731
    b = Brain(find_brain(args.brain))
    found = search(
        b, args.words, split(args.type), split(args.status), args.ref, args.folder, args.body
    )
    shown = found[: args.limit] if args.limit > 0 else found
    if args.json:
        print(
            json.dumps(
                [{k: v for k, v in it.items() if k not in ("refs", "body")} for it in shown],
                indent=2,
                ensure_ascii=False,
            )
        )
        return 0
    for it in shown:
        print(f"{it['id']} [{it['type']}/{it['status']}] {it['summary']} ({it['path']})")
    more = (
        f", {len(found) - len(shown)} not shown (raise --limit)" if len(found) > len(shown) else ""
    )
    print(f"{len(found)} match(es){more}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

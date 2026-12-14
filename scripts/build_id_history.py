"""Append to data/id_history.csv the passage and chunk ids that changed between two ingestions.

Usage:
    cp -R data/processed /tmp/before          # before re-running ingestion
    uv run python scripts/run_ingestion.py
    uv run python scripts/build_id_history.py --old /tmp/before --reason "<why>"

A passage is matched on its content hash within its work (the text did not move, only
its id), then, for passages whose text changed, on its position in the work. A passage
with no match is recorded with an empty new_id (removed). Chunks follow their passage.
Then migrate every stored id with `scripts/migrate_ids.py`.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.ids import content_sha  # noqa: E402

PROCESSED_DIR = REPO_ROOT / "data" / "processed"
HISTORY_PATH = REPO_ROOT / "data" / "id_history.csv"
FIELDS = ["kind", "old_id", "new_id", "match", "content_sha", "date", "reason"]


def _paragraphs(processed_dir: Path) -> dict[str, list[dict]]:
    """work_id -> paragraphs in work order, each with an `index` and a `content_sha`."""
    works = {}
    for path in sorted((processed_dir / "paragraphs").glob("*.json")):
        records = json.loads(path.read_text(encoding="utf-8"))
        for position, record in enumerate(records, start=1):
            record.setdefault("index", position)
            record.setdefault("content_sha", content_sha(record["text"]))
        works[path.stem] = records
    return works


def _chunk_of_paragraph(processed_dir: Path) -> dict[str, str]:
    mapping = {}
    for path in (processed_dir / "chunks").glob("*.json"):
        for chunk in json.loads(path.read_text(encoding="utf-8")):
            for paragraph_id in chunk["paragraph_ids"]:
                mapping[paragraph_id] = chunk["chunk_id"]
    return mapping


def match_passages(old: dict[str, list[dict]], new: dict[str, list[dict]]) -> list[dict]:
    """One row per old passage: its new id, and how it was matched (sha, position, removed)."""
    rows = []
    for work_id, old_records in old.items():
        new_records = new.get(work_id, [])
        by_sha: dict[str, list[dict]] = {}
        for record in new_records:
            by_sha.setdefault(record["content_sha"], []).append(record)
        by_index = {record["index"]: record for record in new_records}
        taken: set[str] = set()
        for record in old_records:
            candidates = [
                r for r in by_sha.get(record["content_sha"], []) if r["paragraph_id"] not in taken
            ]
            match = "sha"
            if not candidates:
                positional = by_index.get(record["index"])
                candidates = (
                    [positional] if positional and positional["paragraph_id"] not in taken else []
                )
                match = "position"
            if candidates:
                # Several identical texts in a work: take the nearest in position.
                target = min(candidates, key=lambda r: abs(r["index"] - record["index"]))
                taken.add(target["paragraph_id"])
                rows.append(_row("passage", record, target["paragraph_id"], match))
            else:
                rows.append(_row("passage", record, "", "removed"))
    return rows


def _row(kind: str, record: dict, new_id: str, match: str) -> dict:
    return {
        "kind": kind,
        "old_id": record["paragraph_id"],
        "new_id": new_id,
        "match": match,
        "content_sha": record["content_sha"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--old", type=Path, required=True, help="processed dir before ingestion")
    parser.add_argument("--new", type=Path, default=PROCESSED_DIR)
    parser.add_argument("--reason", required=True)
    args = parser.parse_args()

    passage_rows = match_passages(_paragraphs(args.old), _paragraphs(args.new))
    old_chunks, new_chunks = _chunk_of_paragraph(args.old), _chunk_of_paragraph(args.new)
    chunk_rows = [
        {
            **row,
            "kind": "chunk",
            "old_id": old_chunks[row["old_id"]],
            "new_id": new_chunks.get(row["new_id"], ""),
        }
        for row in passage_rows
        if row["old_id"] in old_chunks
    ]
    changed = [r for r in passage_rows + chunk_rows if r["old_id"] != r["new_id"]]
    today = dt.date.today().isoformat()
    write_header = not HISTORY_PATH.exists()
    with HISTORY_PATH.open("a", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS)
        if write_header:
            writer.writeheader()
        for row in changed:
            writer.writerow({**row, "date": today, "reason": args.reason})
    counts = {m: sum(r["match"] == m for r in passage_rows) for m in ("sha", "position", "removed")}
    print(f"{len(changed)} changed ids appended to {HISTORY_PATH.name}; passages matched {counts}")


if __name__ == "__main__":
    main()

"""Rewrite stored passage, chunk and section ids through data/id_history.csv.

Usage:
    uv run python scripts/migrate_ids.py [--dry-run] PATH...

Each PATH is a text file (YAML, Markdown, JSON...) or a SQLite database (.db), whose text
columns are rewritten in every table. Only whole ids are replaced, and an id is replaced
once: running the script twice changes nothing.

Without PATH it migrates the default stores: eval/questions.yaml, eval/judgments_*.yaml,
eval/judgments_*.md, data/eval.db and data/app.db. Reports in eval/results/ are records
of past runs and keep their ids; data/id_history.csv translates them.
"""

from __future__ import annotations

import argparse
import csv
import re
import sqlite3
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.ids import CORPUS_ID  # noqa: E402

HISTORY_PATH = REPO_ROOT / "data" / "id_history.csv"

# A stored id: a legacy one ("1907_EC_p13", "1907_EC_c13", "1907_EC_s3") or a current one
# ("bergson_1907_EC_s3_p3"), which a later rebuild may have renumbered. Whole ids only.
ANY_ID = re.compile(
    r"(?<![A-Za-z0-9_])(?P<prefix>[a-z]+_)?\d{4}_[0-9A-Za-z]+(?:_s\d+)?_[pcs]\d+(?![0-9A-Za-z_])"
)


def load_mapping(history_path: Path = HISTORY_PATH) -> dict[str, str]:
    """old id -> latest id, following chains (a -> b, then b -> c gives a -> c)."""
    mapping: dict[str, str] = {}
    with history_path.open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            mapping[row["old_id"]] = row["new_id"]
    for old in list(mapping):
        seen = {old}
        while mapping[old] in mapping and mapping[old] not in seen:
            seen.add(mapping[old])
            mapping[old] = mapping[mapping[old]]
    return mapping


def rewrite(text: str, mapping: dict[str, str], unknown: set[str]) -> str:
    def replace(match: re.Match) -> str:
        old = match.group(0)
        if mapping.get(old):
            return mapping[old]
        if match.group("prefix"):  # a current id that did not change
            return old
        if re.search(r"_s\d+$", old):  # legacy section ids keep their number, gain the prefix
            return f"{CORPUS_ID}_{old}"
        unknown.add(old)  # unknown or removed: kept as it is, and reported
        return old

    return ANY_ID.sub(replace, text)


def migrate_text_file(path: Path, mapping: dict[str, str], dry_run: bool) -> int:
    unknown: set[str] = set()
    before = path.read_text(encoding="utf-8")
    after = rewrite(before, mapping, unknown)
    _report_unknown(path, unknown)
    changed = sum(a != b for a, b in zip(_ids(before), _ids(after), strict=True))
    if after != before and not dry_run:
        path.write_text(after, encoding="utf-8")
    return changed


def _ids(text: str) -> list[str]:
    return [m.group(0) for m in ANY_ID.finditer(text)]


def migrate_sqlite(path: Path, mapping: dict[str, str], dry_run: bool) -> int:
    unknown: set[str] = set()
    changed = 0
    connection = sqlite3.connect(path)
    try:
        tables = [
            r[0] for r in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")
        ]
        for table in tables:
            columns = [r[1] for r in connection.execute(f'PRAGMA table_info("{table}")')]
            for rowid, *values in connection.execute(
                f'SELECT rowid, {", ".join(f"[{c}]" for c in columns)} FROM "{table}"'
            ).fetchall():
                updates = {}
                for column, value in zip(columns, values, strict=True):
                    if isinstance(value, str) and ANY_ID.search(value):
                        new_value = rewrite(value, mapping, unknown)
                        if new_value != value:
                            updates[column] = new_value
                if updates:
                    changed += 1
                    assignments = ", ".join(f"[{c}] = ?" for c in updates)
                    connection.execute(
                        f'UPDATE "{table}" SET {assignments} WHERE rowid = ?',
                        [*updates.values(), rowid],
                    )
        if not dry_run:
            connection.commit()
    finally:
        connection.close()
    _report_unknown(path, unknown)
    return changed


def _report_unknown(path: Path, unknown: set[str]) -> None:
    if unknown:
        sample = ", ".join(sorted(unknown)[:5])
        print(f"  {path}: {len(unknown)} ids not in the history, left as they are ({sample})")


def default_paths() -> list[Path]:
    eval_dir = REPO_ROOT / "eval"
    paths = [eval_dir / "questions.yaml"]
    paths += sorted(eval_dir.glob("judgments_*.yaml")) + sorted(eval_dir.glob("judgments_*.md"))
    paths += [REPO_ROOT / "data" / "eval.db", REPO_ROOT / "data" / "app.db"]
    return [p for p in paths if p.exists()]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("paths", nargs="*", type=Path)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    mapping = load_mapping()
    for path in args.paths or default_paths():
        if path.suffix == ".db":
            print(f"{path}: {migrate_sqlite(path, mapping, args.dry_run)} rows rewritten")
        else:
            print(f"{path}: {migrate_text_file(path, mapping, args.dry_run)} ids rewritten")


if __name__ == "__main__":
    main()

"""Tests for src/ids.py, scripts/build_id_history.py and scripts/migrate_ids.py."""

from __future__ import annotations

import csv
import sqlite3

import pytest

from scripts import migrate_ids
from scripts.build_id_history import FIELDS, match_passages
from src.ids import (
    PASSAGE_ID_IN_TEXT,
    UnitId,
    chunk_id,
    content_sha,
    parse_chunk_id,
    parse_passage_id,
    parse_section_id,
    passage_id,
    section_id,
)


def test_ids_round_trip_with_a_work_id_holding_underscores():
    assert passage_id("1934_PM", 3, 2) == "bergson_1934_PM_s3_p2"
    assert parse_passage_id("bergson_1934_PM_s3_p2") == UnitId("bergson", "1934_PM", 3, 2)
    assert parse_chunk_id(chunk_id("1932_2S", 1, 62)) == UnitId("bergson", "1932_2S", 1, 62)
    assert parse_section_id(section_id("1907_EC", 4)) == ("bergson", "1907_EC", 4)


@pytest.mark.parametrize(
    "value", ["1907_EC_p25", "bergson_1907_EC_p25", "bergson_1907_EC_s3_c15", "Bergson_1907_EC_s3"]
)
def test_parse_passage_id_rejects_other_shapes(value):
    with pytest.raises(ValueError, match="not a passage_id"):
        parse_passage_id(value)


def test_passage_ids_are_found_in_free_text():
    text = "« ... » [bergson_1907_EC_s3_p15], voir bergson_1932_2S_s1_p62 et 1907_EC_p25."
    assert PASSAGE_ID_IN_TEXT.findall(text) == ["bergson_1907_EC_s3_p15", "bergson_1932_2S_s1_p62"]


def _record(pid: str, index: int, text: str) -> dict:
    return {"paragraph_id": pid, "index": index, "content_sha": content_sha(text)}


def test_history_matches_moved_text_by_hash_then_changed_text_by_position():
    old = {"W": [_record("W_p1", 1, "a"), _record("W_p2", 2, "b"), _record("W_p3", 3, "c")]}
    # "a" moved to section 2, "b" was edited in place, "c" was removed.
    new = {
        "W": [
            _record("x_W_s1_p1", 1, "z"),
            _record("x_W_s1_p2", 2, "b2"),
            _record("x_W_s2_p1", 3, "a"),
        ]
    }
    rows = {r["old_id"]: (r["new_id"], r["match"]) for r in match_passages(old, new)}
    assert rows == {
        "W_p1": ("x_W_s2_p1", "sha"),
        "W_p2": ("x_W_s1_p2", "position"),
        "W_p3": ("", "removed"),
    }


@pytest.fixture
def history(tmp_path):
    path = tmp_path / "id_history.csv"
    rows = [
        ("passage", "1907_EC_p25", "bergson_1907_EC_s3_p15"),
        ("chunk", "1907_EC_c25", "bergson_1907_EC_s3_c15"),
        ("passage", "bergson_1907_EC_s3_p15", "bergson_1907_EC_s3_p16"),  # a later rebuild
    ]
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS)
        writer.writeheader()
        for kind, old, new in rows:
            writer.writerow({"kind": kind, "old_id": old, "new_id": new})
    return migrate_ids.load_mapping(path)


def test_mapping_follows_chains(history):
    assert history["1907_EC_p25"] == "bergson_1907_EC_s3_p16"


def test_rewrite_replaces_whole_legacy_ids_once(history):
    unknown: set[str] = set()
    text = "[1907_EC_p25] 1907_EC_c25 1907_EC_s3 x1907_EC_p25 1907_EC_p250 1907_EC_p9"
    once = migrate_ids.rewrite(text, history, unknown)
    assert once == (
        "[bergson_1907_EC_s3_p16] bergson_1907_EC_s3_c15 bergson_1907_EC_s3 "
        "x1907_EC_p25 1907_EC_p250 1907_EC_p9"
    )
    assert unknown == {"1907_EC_p250", "1907_EC_p9"}
    assert migrate_ids.rewrite(once, history, set()) == once


def test_sqlite_text_columns_are_rewritten(tmp_path, history):
    db = tmp_path / "app.db"
    with sqlite3.connect(db) as connection:
        connection.execute("CREATE TABLE t (chunk_id TEXT, ids JSON, rank INTEGER)")
        connection.execute("INSERT INTO t VALUES ('1907_EC_c25', '[\"1907_EC_p25\"]', 1)")
    assert migrate_ids.migrate_sqlite(db, history, dry_run=False) == 1
    with sqlite3.connect(db) as connection:
        row = connection.execute("SELECT * FROM t").fetchone()
    assert row == ("bergson_1907_EC_s3_c15", '["bergson_1907_EC_s3_p16"]', 1)


def test_rewrite_follows_a_later_rebuild_of_current_ids(history):
    text = "bergson_1907_EC_s3_p15 bergson_1907_EC_s3_p1 bergson_1907_EC_s3"
    assert migrate_ids.rewrite(text, history, set()) == (
        "bergson_1907_EC_s3_p16 bergson_1907_EC_s3_p1 bergson_1907_EC_s3"
    )

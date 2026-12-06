"""SQLite history of retrieval replays: one `eval_runs` row per configuration
and replay, one `eval_items` row per question of that run."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS eval_runs (
    run_id INTEGER PRIMARY KEY,
    replay_id TEXT NOT NULL,
    config_name TEXT NOT NULL,
    config_hash TEXT NOT NULL,
    config_json TEXT NOT NULL,
    gold_hash TEXT NOT NULL,
    chunks_hash TEXT NOT NULL,
    git_commit TEXT NOT NULL,
    git_dirty INTEGER NOT NULL,
    UNIQUE (replay_id, config_name)
);
CREATE TABLE IF NOT EXISTS eval_items (
    run_id INTEGER NOT NULL REFERENCES eval_runs (run_id),
    question_id TEXT NOT NULL,
    metrics_json TEXT NOT NULL,
    latency_ms REAL NOT NULL,
    retrieved_json TEXT NOT NULL,
    PRIMARY KEY (run_id, question_id)
);
"""


def save_replay(
    db_path: Path,
    *,
    replay_id: str,
    provenance: dict[str, str | int],
    configs: dict[str, dict],
    config_hashes: dict[str, str],
    question_ids: list[str],
    scores: dict[str, dict[str, list[float]]],
    latencies_ms: dict[str, dict[str, float]],
    rankings: dict[str, dict[str, list[str]]],
) -> None:
    """Write a whole replay in one transaction. `scores` is config -> metric
    -> values in `question_ids` order."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path)
    try:
        connection.executescript(SCHEMA)
        with connection:
            for name, config in configs.items():
                run_id = connection.execute(
                    "INSERT INTO eval_runs (replay_id, config_name, config_hash, config_json, "
                    "gold_hash, chunks_hash, git_commit, git_dirty) VALUES (?,?,?,?,?,?,?,?)",
                    (
                        replay_id,
                        name,
                        config_hashes[name],
                        json.dumps(config, sort_keys=True),
                        provenance["gold_hash"],
                        provenance["chunks_hash"],
                        provenance["git_commit"],
                        provenance["git_dirty"],
                    ),
                ).lastrowid
                connection.executemany(
                    "INSERT INTO eval_items VALUES (?,?,?,?,?)",
                    [
                        (
                            run_id,
                            question_id,
                            json.dumps({m: v[i] for m, v in scores[name].items()}),
                            latencies_ms[name][question_id],
                            json.dumps(rankings[name][question_id]),
                        )
                        for i, question_id in enumerate(question_ids)
                    ],
                )
    finally:
        connection.close()

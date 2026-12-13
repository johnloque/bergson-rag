"""Final passage list and call log of spike S11 (eval/scripts/run_s11.py)."""

from __future__ import annotations

import json
from datetime import UTC, datetime

from eval.scripts import run_s11
from eval.scripts.run_s11 import calls_of, final_passages


def test_reads_the_last_passages_line_in_order():
    answer = (
        "Passages: bergson_1888_EDIC_s1_p1\n\nRéponse...\n"
        "**Passages:** bergson_1907_EC_s3_p15, bergson_1934_PM_s2_p13, "
        "bergson_1907_EC_s3_p15, bergson_1919_ES_s5_p1\n"
        "bergson_1907_EC_s3_p15: question as typed"
    )
    assert final_passages(answer) == [
        "bergson_1907_EC_s3_p15",
        "bergson_1934_PM_s2_p13",
        "bergson_1919_ES_s5_p1",
    ]


def test_reads_a_passages_line_with_a_space_before_the_colon():
    answer = (
        "Passages : bergson_1888_EDIC_s5_p16, bergson_1907_EC_s6_p108\n\n"
        "- bergson_1888_EDIC_s5_p16 : question as typed"
    )
    assert final_passages(answer) == ["bergson_1888_EDIC_s5_p16", "bergson_1907_EC_s6_p108"]
    assert final_passages("**Passages\u202f:** bergson_1896_MM_s5_p41") == [
        "bergson_1896_MM_s5_p41"
    ]


def test_no_passages_line():
    assert final_passages("Le corpus ne dit rien de Heidegger.") is None


def test_empty_list():
    assert final_passages("Passages: (none)") == []


def test_calls_of_ignores_an_earlier_attempt(tmp_path, monkeypatch):
    log = tmp_path / "calls.jsonl"
    calls = [
        ("2026-12-10T10:06:22.000+00:00", "C2/Q034", "search", ["bergson_1934_PM_s3_p7"]),
        ("2026-12-10T13:25:11.000+00:00", "C2/Q034", "search", ["bergson_1934_PM_s8_p18"]),
        ("2026-12-10T13:25:12.000+00:00", "C2/Q035", "search", ["bergson_1932_2S_s1_p57"]),
        ("2026-12-10T13:25:20.000+00:00", "C2/Q034", "read_span", ["bergson_1934_PM_s3_p43"]),
    ]
    log.write_text(
        "".join(
            json.dumps({"time": t, "run": r, "tool": tool, "passage_ids": ids}) + "\n"
            for t, r, tool, ids in calls
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(run_s11, "CALL_LOG", log)
    since = datetime(2026, 12, 10, 13, 25, tzinfo=UTC)
    assert calls_of("C2/Q034", since) == ([["bergson_1934_PM_s8_p18"]], ["bergson_1934_PM_s3_p43"])

"""Final passage list and call log of spike S11 (eval/scripts/run_s11.py)."""

from __future__ import annotations

import json
from datetime import UTC, datetime

from eval.scripts import run_s11
from eval.scripts.run_s11 import calls_of, final_passages


def test_reads_the_last_passages_line_in_order():
    answer = (
        "Passages: 1888_EDIC_p1\n\nRéponse...\n"
        "**Passages:** 1907_EC_p25, 1934_PM_p16, 1907_EC_p25, 1919_ES_p101\n"
        "1907_EC_p25: question as typed"
    )
    assert final_passages(answer) == ["1907_EC_p25", "1934_PM_p16", "1919_ES_p101"]


def test_reads_a_passages_line_with_a_space_before_the_colon():
    answer = "Passages : 1888_EDIC_p166, 1907_EC_p424\n\n- 1888_EDIC_p166 : question as typed"
    assert final_passages(answer) == ["1888_EDIC_p166", "1907_EC_p424"]
    assert final_passages("**Passages\u202f:** 1896_MM_p245") == ["1896_MM_p245"]


def test_no_passages_line():
    assert final_passages("Le corpus ne dit rien de Heidegger.") is None


def test_empty_list():
    assert final_passages("Passages: (none)") == []


def test_calls_of_ignores_an_earlier_attempt(tmp_path, monkeypatch):
    log = tmp_path / "calls.jsonl"
    calls = [
        ("2026-12-10T10:06:22.000+00:00", "C2/Q034", "search", ["1934_PM_p31"]),
        ("2026-12-10T13:25:11.000+00:00", "C2/Q034", "search", ["1934_PM_p170"]),
        ("2026-12-10T13:25:12.000+00:00", "C2/Q035", "search", ["1932_2S_p57"]),
        ("2026-12-10T13:25:20.000+00:00", "C2/Q034", "read_span", ["1934_PM_p67"]),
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
    assert calls_of("C2/Q034", since) == ([["1934_PM_p170"]], ["1934_PM_p67"])

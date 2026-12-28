"""What Claude makes of the figures of use (src/api/commentary.py), with a stand-in for Claude Code:
nothing is spent."""

from __future__ import annotations

import json
from datetime import date

import pytest
from fastapi.testclient import TestClient

from src.api import commentary
from src.api.agent import ClaudeCode
from src.api.main import app
from src.api.monitoring import read_monitoring
from src.api.schemas import AnswerUse, MonitoringResponse, Outcomes, Trees, WorkUse
from tests.test_live_chat import FAKE

SAID = {"books": "Trop tôt.", "time": None, "tools": None, "trees": None, "cost": None,
        "endings": "Tout va au bout."}  # fmt: skip


def figures(inquiries=12, read=60) -> MonitoringResponse:
    answer = AnswerUse(conversation_id=4242, at="2026-01-01T12:00:00Z", inquiry=True,
                       status="complete", problem=None, cost=1.5, seconds=60)  # fmt: skip
    works = [
        WorkUse(work_id="1900_R", title="Le rire", year=1900, passages=25, read=read, cited=10),
        WorkUse(work_id="1896_MM", title="Matière et mémoire", year=1896, passages=75, read=20),
    ]
    trees = Trees(shapes=[], types={}, untyped=0, counter_checks=0, trees_with_counter_check=0,
                  starts={}, starts_unrecorded=0, verdicts={}, verdicts_unrecorded=0)  # fmt: skip
    return MonitoringResponse(
        today="2026-01-02", first_day="2026-01-01", activity=[], inquiries=inquiries,
        inquiries_with_citations=inquiries, unreadable_traces=0, works=works, tools=[],
        trees=trees, answers=[answer], replays=0, outcomes=Outcomes(finished=inquiries),
    )  # fmt: skip


@pytest.fixture
def asked(tmp_path, monkeypatch):
    """Plays one result of Claude Code; keeps what it was told."""
    log, play = tmp_path / "log", tmp_path / "play.json"
    monkeypatch.setenv("FAKE_CLAUDE", str(play))
    monkeypatch.setenv("BERGSON_CHAT_ENGINE", "claude")

    class Asked:
        settings = ClaudeCode(program=str(FAKE), folder=str(tmp_path / "chat"))
        client = TestClient(app)

        def show(self, shown: MonitoringResponse):
            app.dependency_overrides[read_monitoring] = lambda: shown

        def answer(self, first=(), **result):
            whole = {"first": list(first), "resumed": [], "log": str(log), "result": result}
            play.write_text(json.dumps(whole), encoding="utf-8")

        def told(self) -> list:
            if not log.exists():
                return []
            return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]

    app.dependency_overrides[commentary.get_settings] = lambda: Asked.settings
    use = Asked()
    use.show(figures())
    use.answer([{"type": "system"}], structured_output=SAID)
    yield use
    app.dependency_overrides.clear()


def test_reading_the_page_asks_nothing(asked):
    got = asked.client.get("/monitoring/comment").json()
    assert (got, asked.told()) == ({"comment": None, "problem": None}, [])


def test_a_comment_is_written_once_and_goes_with_its_figures(asked):
    first = asked.client.post("/monitoring/comment").json()["comment"]
    assert (first["sections"], first["cost"]) == (SAID, 0.01)
    assert asked.client.post("/monitoring/comment").json()["comment"] == first
    assert asked.client.get("/monitoring/comment").json()["comment"] == first
    assert sum(isinstance(line, list) for line in asked.told()) == 1  # started once
    asked.show(figures(inquiries=13))
    assert asked.client.get("/monitoring/comment").json()["comment"] is None


def test_claude_gets_the_figures_alone_and_no_tool(asked):
    asked.client.post("/monitoring/comment")
    command, message = asked.told()[:2]
    assert command[command.index("--tools") + 1] == ""
    assert "--mcp-config" not in command and "--no-session-persistence" in command
    sent = message["message"]["content"]
    assert "4242" not in sent and "conversation" not in sent
    assert json.loads(sent)["cost"]["with_inquiry"]["dollars"]["total"] == 1.5


@pytest.mark.parametrize(
    ("inquiries", "read", "shares"), [(12, 60, 75), (9, 60, None), (12, 5, None)]
)
def test_no_share_is_sent_when_the_page_shows_none(inquiries, read, shares):
    book = commentary.told(figures(inquiries, read), None, date(2026, 1, 2))["books"][0]
    assert (book.get("read_percent"), book["corpus_percent"]) == (shares, 25)
    assert "cited_percent" not in book  # ten passages cited


@pytest.mark.parametrize(
    ("played", "code"),
    [
        ({"is_error": True}, "failed"),
        ({"structured_output": {"books": "seul"}}, "failed"),
        ({"is_error": True, "subtype": "error_max_budget_usd"}, "budget"),
    ],
)
def test_a_failure_is_named_and_nothing_is_kept(asked, played, code):
    asked.answer([{"type": "system"}], **played)
    response = asked.client.post("/monitoring/comment")
    assert (response.status_code, response.json()["detail"]) == (502, code)
    assert asked.client.get("/monitoring/comment").json()["comment"] is None


def test_without_claude_the_page_is_told_so(asked, monkeypatch):
    monkeypatch.setenv("BERGSON_CHAT_ENGINE", "replay")
    assert asked.client.get("/monitoring/comment").json()["problem"] == "no_engine"
    assert asked.client.post("/monitoring/comment").status_code == 503
    assert asked.told() == []

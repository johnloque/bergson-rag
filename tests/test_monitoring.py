"""The figures of the page /suivi (src/api/monitoring.py). Invented conversations and traces, in
temporary folders: no corpus, no Qdrant, no model."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

from src.api import persistence
from src.api.db import get_session
from src.api.main import app
from src.api.models import ChatMessageRow, Conversation
from src.api.monitoring import get_active, get_corpus
from src.api.traces import get_trace_store
from src.trace.store import JsonTraceStore

MM, EC = "bergson_1896_MM_s2_p6", "bergson_1907_EC_s3_p5"
AT = datetime(2026, 1, 1, 12)  # noon UTC: the same day on nearly every clock


def call(tool, *returned, ms=10, **more):
    return {"id": "c1", "question": "q0", "tool": tool, "arguments": {}, "returned": list(returned),
            "time": "2026-01-01T12:00:00+00:00", "ms": ms, **more}  # fmt: skip


def trace(n: int, **changes) -> dict:
    return {
        "trace_id": f"t-20260101-{n:08x}", "format": 3, "question": "Q", "types": [2],
        "created": "2026-01-01T12:00:00+00:00", "agent": "essai", "relations": [],
        "questions": [
            {"id": "q0", "parent": None, "kind": "question", "text": "Q", "hypothesis": "H"},
            {"id": "q1", "parent": "q0", "kind": "question", "type": 2, "text": "A",
             "hypothesis": "H"},
            {"id": "q2", "parent": "q1", "kind": "counter_check", "text": "B"},
        ],
        "calls": [
            call("search", MM, EC, ms=1000), call("search", MM, ms=3000),
            call("read_span", MM), call("search", EC, ms=9000, failed=True),
        ],
        "moves": [
            {"id": "m1", "kind": "raises", "creates": "q1", "note": "n",
             "rests_on": [{"passage": MM, "quote": "x"}]},
            {"id": "m2", "kind": "answers", "question": "q1", "note": "n",
             "verdicts": [{"question": "q1", "verdict": "open"}]},
            {"id": "m3", "kind": "answers", "question": "q1", "note": "n",
             "verdicts": [{"question": "q1", "verdict": "refuted"}]},
        ],
        "stop": {"reason": "natural", "note": "n"},
        "answer": {"passages": [], "parts": [],
                   "citations": [{"part": 0, "passage": EC}, {"part": 1, "passage": EC}]},
        **changes,
    }  # fmt: skip


OLD = {"stop": {"reason": "natural", "note": "n"}, "answer": None}
CUT = {"stop": None, "answer": None}


@pytest.fixture
def use(tmp_path):
    """Gives what fills the base and the traces, then what reads the route."""
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    SQLModel.metadata.create_all(engine)
    active: set[int] = set()

    class Use:
        folder = tmp_path

        def traces(self, *traces):
            for t in traces:
                (tmp_path / f"{t['trace_id']}.json").write_text(json.dumps(t), encoding="utf-8")

        def thread(self, id, *messages, running=False, at=AT):
            """Each message: None for one of the user, else (run, status, trace number or None)."""
            if running:
                active.add(id)
            with Session(engine) as session:
                session.add(Conversation(id=id, created_at=at))
                for rank, m in enumerate(messages):
                    about, status, n = m or (None, None, None)
                    parts = [{"type": "data", "name": "run", "data": about}] if m else []
                    session.add(ChatMessageRow(
                        conversation_id=id, rank=rank, id=f"{id}-{rank}", status=status,
                        role="assistant" if m else "user", parts=parts, created_at=at,
                        trace_id=n and trace(n)["trace_id"]))  # fmt: skip
                session.commit()

        def led(self, *numbers):
            """One conversation that led these inquiries to their end."""
            sent = [m for n in numbers for m in (None, (ran(answered=True), "complete", n))]
            self.thread(100, *sent)

        def read(self) -> dict:
            response = TestClient(app).get("/monitoring")
            assert response.status_code == 200, response.text
            return response.json()

    def session():
        with Session(engine) as opened:
            yield opened

    Use.engine = engine
    app.dependency_overrides |= {
        get_session: session,
        get_trace_store: lambda: JsonTraceStore(tmp_path),
        get_corpus: lambda: {"1896_MM": 3, "1907_EC": 1},
        get_active: lambda: active,
    }
    yield Use()
    app.dependency_overrides.clear()


def ran(**more) -> dict:
    return {"engine": "claude", "cost": 0.5, "seconds": 60, **more}


def test_a_first_installation_is_empty(use):
    read = use.read()
    assert (read["activity"], read["inquiries"], read["answers"], read["tools"]) == ([], 0, [], [])
    assert (len(read["works"]), read["first_day"]) == (8, None)


def test_a_missing_folder_of_traces_is_no_error(use):
    app.dependency_overrides[get_trace_store] = lambda: JsonTraceStore(use.folder / "none")
    use.led(1)
    read = use.read()
    assert (read["inquiries"], read["unreadable_traces"]) == (0, 1)


def test_works_count_a_passage_once_per_inquiry(use):
    use.traces(trace(1), trace(2, **OLD))
    use.led(1, 2)
    read = use.read()
    works = {w["work_id"]: [w[k] for k in ("passages", "read", "opened", "cited")]
             for w in read["works"]}  # fmt: skip
    assert works["1896_MM"] == [3, 2, 2, 0]  # found twice in each inquiry
    assert works["1907_EC"] == [1, 2, 0, 1]  # read in the answer of a search
    assert works["1900_R"] == [None, 0, 0, 0]
    assert (read["inquiries"], read["inquiries_with_citations"]) == (2, 1)


def test_an_inquiry_led_outside_the_conversations_is_not_counted(use):
    use.traces(trace(1), trace(2), trace(3))
    (use.folder / "t-20260101-0000000a.json").write_text("{", encoding="utf-8")
    use.led(1)
    read = use.read()
    assert (read["inquiries"], read["outcomes"]["finished"]) == (1, 1)
    assert (read["unreadable_traces"], sum(w["cited"] for w in read["works"])) == (0, 1)
    assert sum(d["inquiries"] for d in read["activity"]) == 1


def test_every_conversation_of_the_sidebar_counts_and_no_other(use):
    replay = ({"engine": "replay", "answered": True}, "complete")
    use.traces(trace(1), trace(2), trace(3))
    use.led(1)
    use.thread(2, None, (*replay, 2))
    use.thread(3, None, (*replay, 1))  # the inquiry of the first one, told again
    use.thread(4, None, (ran(), "complete", None))
    use.thread(5)  # a search of the former interface
    shown = TestClient(app).get("/conversations").json()["conversations"]
    read = use.read()
    assert {a["conversation_id"] for a in read["answers"]} == {c["conversation_id"] for c in shown}
    assert sum(d["conversations"] for d in read["activity"]) == len(shown) == 4
    assert (read["inquiries"], read["outcomes"]["finished"]) == (2, 2)


def test_tools_leave_failed_and_untimed_calls_out_of_the_median(use):
    calls = [call("uses_by_work", ms=None)]
    use.traces(trace(1), trace(2, calls=calls))
    use.led(1, 2)
    search, read_span, uses = use.read()["tools"]
    assert search == {
        "tool": "search", "calls": 3, "failed": 1, "timed": 2, "median_ms": 2000, "p95_ms": None
    }  # fmt: skip
    assert (read_span["calls"], read_span["median_ms"]) == (1, 10)
    assert (uses["timed"], uses["median_ms"]) == (0, None)


@pytest.mark.parametrize(("n", "p95"), [(19, None), (20, 19), (21, 20), (100, 95)])
def test_the_95th_percentile_is_a_time_measured_and_needs_twenty(use, n, p95):
    use.traces(trace(1, calls=[call("search", ms=ms) for ms in range(n, 0, -1)]))
    use.led(1)
    assert use.read()["tools"][0]["p95_ms"] == p95


def test_trees(use):
    alone = trace(2, questions=trace(1)["questions"][:1], moves=[])
    use.traces(trace(1), alone)
    use.led(1, 2)
    trees = use.read()["trees"]
    assert trees["shapes"] == [{"questions": 2, "depth": 2}]
    assert (trees["types"], trees["untyped"]) == ({"2": 1}, 0)
    assert (trees["counter_checks"], trees["trees_with_counter_check"]) == (1, 1)
    assert (trees["starts"], trees["starts_unrecorded"]) == ({"passage": 1}, 1)
    # The last verdict holds; the two q0 have a hypothesis and no verdict
    assert (trees["verdicts"], trees["verdicts_unrecorded"]) == ({"refuted": 1}, 2)


def test_an_unreadable_trace_is_counted_apart(use):
    use.traces(trace(1))
    (use.folder / "t-20260101-0000000a.json").write_text("{", encoding="utf-8")
    (use.folder / "t-20260101-0000000b.json").write_text("{}", encoding="utf-8")
    use.led(1, 10, 11)
    read = use.read()
    assert (read["inquiries"], read["unreadable_traces"]) == (1, 2)


def test_a_message_after_an_inquiry_keeps_its_id_and_is_a_direct_answer(use):
    use.traces(trace(1))
    use.thread(1, None, (ran(answered=True), "complete", 1), None, (ran(), "complete", 1))
    assert [a["inquiry"] for a in use.read()["answers"]] == [True, False]


def test_an_inquiry_taken_up_again_is_judged_on_its_last_answer(use):
    use.traces(trace(1))
    use.thread(1, None, (ran(), "stopped", 1), None, (ran(answered=True), "complete", 1))
    read = use.read()
    assert [a["inquiry"] for a in read["answers"]] == [True, True]
    assert read["outcomes"]["finished"] == 1


def test_messages_split_by_a_remark_are_one_answer(use):
    first = {"engine": "claude"}  # cost and time stand on the last message
    use.thread(1, None, (first, "complete", None), None, (ran(remark=True), "complete", None))
    read = use.read()
    assert [(a["cost"], a["seconds"]) for a in read["answers"]] == [(0.5, 60)]
    assert read["activity"][0]["messages"] == 2


def test_what_was_not_kept_is_null(use):
    use.thread(1, None, ({"engine": "claude", "seconds": 4}, "stopped", None))
    use.thread(2, None, ({"engine": "replay", "answered": True}, "complete", None))
    read = use.read()
    answer, replay = read["answers"]
    assert (answer["cost"], answer["seconds"], answer["status"]) == (None, 4, "stopped")
    assert (replay["cost"], replay["seconds"], replay["status"]) == (None, None, "complete")


def test_outcomes(use):
    use.traces(trace(1), trace(2, **OLD), *(trace(n, **CUT) for n in range(3, 8)))
    use.thread(1, None, (ran(), "stopped", 3))
    use.thread(2, None, (ran(problem="quota"), "failed", 4))
    use.thread(3, None, ({"engine": "claude"}, "running", 5), running=True)
    use.thread(4, None, ({"engine": "claude"}, "running", 6))  # the tool was stopped since
    use.led(1)
    use.thread(5, None, (ran(), "complete", 2))
    use.thread(6, None, (ran(), "complete", 7))
    read = use.read()
    assert read["outcomes"] == {
        "finished": 2, "interrupted": 2, "failed": 1, "running": 1, "unfinished": 1
    }  # fmt: skip
    assert [a["problem"] for a in read["answers"]] == [None, "quota", *[None] * 5]


def test_a_message_never_answered_is_interrupted(use):
    use.thread(1, None)
    assert [a["status"] for a in use.read()["answers"]] == ["interrupted"]


def test_activity_by_day_leaves_out_a_conversation_without_a_message(use):
    use.traces(trace(1))
    use.thread(1, None, (ran(), "complete", 1))
    use.thread(2)
    day = datetime(2026, 1, 1, 12, tzinfo=UTC).astimezone().date().isoformat()
    assert use.read()["activity"] == [
        {"day": day, "conversations": 1, "messages": 1, "inquiries": 1}
    ]


def test_a_period_holds_both_its_days_and_every_figure(use):
    use.traces(trace(1), trace(2), trace(3))
    for n in (1, 2, 3):
        use.thread(n, None, (ran(answered=True), "complete", n), at=AT + timedelta(days=n))
    first = AT.replace(tzinfo=UTC).astimezone().date()
    day = [(first + timedelta(days=n)).isoformat() for n in range(6)]

    def read(**asked):
        got = TestClient(app).get("/monitoring", params=asked).json()
        assert got["first_day"] == day[1]
        assert got["inquiries"] == len(got["answers"]) == len(got["activity"])
        assert got["inquiries"] == got["outcomes"]["finished"]
        assert sum(t["calls"] for t in got["tools"]) == 4 * got["inquiries"]
        return [d["day"] for d in got["activity"]]

    assert read() == day[1:4]
    assert read(since=day[2]) == day[2:4]
    assert read(since=day[1], until=day[2]) == day[1:3]
    assert read(since=day[5]) == []


def test_reading_writes_nothing(use):
    use.traces(trace(1))
    use.thread(1, None, ({"engine": "claude"}, "running", 1))
    before = (use.folder / "t-20260101-00000001.json").read_bytes()
    use.read()
    assert (use.folder / "t-20260101-00000001.json").read_bytes() == before
    with Session(use.engine) as session:
        assert persistence.get_chat_messages(session, 1)[-1]["status"] == "running"


def test_a_message_written_again_keeps_its_date(use):
    use.thread(1, None)
    with Session(use.engine) as session:
        messages = persistence.get_chat_messages(session, 1)
        persistence.save_chat_messages(session, 1, messages)
        assert session.get(ChatMessageRow, (1, 0)).created_at == AT

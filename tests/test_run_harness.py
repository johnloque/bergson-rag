"""Harness comparison: what the script reads in a transcript, and what a blind page hides."""

import json

import pytest

from eval.scripts import run_harness as h

P1, P2 = "bergson_1907_EC_s3_p15", "bergson_1888_EDIC_s4_p31"


def session(*calls, version="v4", result=None, tools=None):
    tools = h.mcp(h.TOOLS[version]) if tools is None else tools
    messages = [
        {
            "type": "system",
            "subtype": "init",
            "tools": tools,
            "mcp_servers": [{"name": "bergson", "status": "connected"}],
        }
    ]
    for i, (tool, text, error) in enumerate(calls):
        use = {"type": "tool_use", "id": f"t{i}", "name": f"mcp__bergson__{tool}", "input": {}}
        back = {"type": "tool_result", "tool_use_id": f"t{i}", "content": text, "is_error": error}
        messages += [{"message": {"content": [use]}}, {"message": {"content": [back]}}]
    return [*messages, result or {"type": "result", "subtype": "success", "result": "ok"}]


@pytest.fixture
def traces(tmp_path, monkeypatch):
    monkeypatch.setattr(h, "TRACES", tmp_path)
    for name, stop in (
        ("t-20261221-aaaaaaaa", {"reason": "natural"}),
        ("t-20261221-bbbbbbbb", None),
    ):
        (tmp_path / f"{name}.json").write_text(json.dumps({"trace_id": name, "stop": stop}))


def wrote(trace_id):
    return ("write_trace", json.dumps({"trace_id": trace_id}), False)


def test_verdict_on_the_trace(traces):
    assert h.verdict("v4", session(wrote("t-20261221-aaaaaaaa")), False)[0] == "ok"
    assert h.verdict("v4", session(wrote("t-20261221-bbbbbbbb")), False)[0] == "failed"
    assert h.verdict("v4", session(), False) == ("failed", "trace not closed")
    assert h.verdict("v3", session(version="v3"), False)[0] == "ok"
    unanswered = h.verdict("v7", session(wrote("t-20261221-aaaaaaaa"), version="v7"), False)
    assert unanswered == ("failed", "answer not recorded in the trace")


def test_verdict_failures_and_incidents(traces):
    over = {"type": "result", "subtype": "error_max_budget_usd", "is_error": True}
    broken = {"type": "result", "subtype": "success", "is_error": True, "result": "API"}
    assert h.verdict("v3", session(version="v3", result=over), False)[0] == "failed"
    assert h.verdict("v3", session(version="v3", result=broken), False)[0] == "incident"
    assert h.verdict("v3", session(version="v3"), True) == ("failed", "time exceeded")
    # v3 must not even see the harness tools
    assert h.verdict("v3", session(tools=h.mcp(h.TOOLS["v4"])), False)[0] == "incident"


def test_a_preview_is_an_incident_and_a_refusal_is_not(traces):
    preview = ("search", "<persisted-output>\nOutput too large (56.9KB)", False)
    refusal = ("search", "Unknown work_ids", True)
    closed = wrote("t-20261221-aaaaaaaa")
    assert h.verdict("v4", session(preview, closed), False)[0] == "incident"
    assert h.verdict("v4", session(refusal, closed), False)[0] == "ok"


def test_citations_are_checked_against_what_was_read():
    found = {"passages": [{"passage_id": P1, "text": "La vie est une création.", "start_word": 0}]}
    lead = {"works": [{"leads": [{"passage_id": P2, "extract": "la durée toute pure"}]}]}
    calls = h.tool_calls(
        session(("search", json.dumps(found), False), ("uses_by_work", json.dumps(lead), False))
    )
    texts = h.texts_read(calls)
    assert list(texts) == [P1]
    assert h.works(texts) == ["1907_EC"]
    good = f"Il dit que « la vie » [hors], « La vie est une création » [{P1}]."
    assert h.bad_citations(good, texts) == []  # the first letter may change case
    assert len(h.bad_citations(f"« la Vie » [{P1}]", texts)) == 1
    assert len(h.bad_citations(f"« la durée toute pure » [{P2}]", texts)) == 1


def test_a_blind_page_hides_list_and_trace():
    answer = (
        f"Trace close.\n\n**Passages :** {P1}, {P2}\n\n- `{P1}` : q1, query « x »\n{P2}: q0\n"
        "\n---\n"
        f"## Le problème\n\nLa vie [{P1}].\n\nTrace : `t-20261221-aaaaaaaa`"
    )
    assert h.page(answer) == f"### Le problème\n\nLa vie [{P1}]."
    assert h.tells("Il garde « la trace » du passé.") == []
    assert len(h.tells("La contre-épreuve ne trouve rien.")) == 1


def test_what_lexical_field_may_have_brought():
    field = {"groups": [{"words": [{"word": "veille"}], "also": ["sommeil"]}]}
    calls = [
        {"tool": "search", "input": {"queries": [{"query": "le rêve"}]}, "text": P1},
        {"tool": "lexical_field", "input": {"terms": ["rêve"]}, "text": json.dumps(field)},
        {"tool": "search", "input": {"queries": [{"query": "l'état de veille"}]},
         "text": f"{P1} {P2}"},
    ]  # fmt: skip
    # P1 was met before; « sommeil » was never asked for
    assert h.through_fields(calls, "Qu'est-ce que le rêve ?") == ({"veille"}, {P2})
    # a word of the user's question owes nothing to the tool
    assert h.through_fields(calls, "Le rêve et la veille ?") == (set(), set())


def test_a_copy_is_a_run_of_the_texts_not_grammar_nor_the_question():
    runs = {("la", "duree", "toute", "pure"), ("est", "ce", "que", "le")}
    asked = "Qu'est-ce que le temps ?"
    assert h.copied("Qu'est-ce que la durée toute pure ?", asked, runs, 4) == [
        "la duree toute pure"
    ]
    assert h.copied("Est-ce que le moi change ?", asked, runs, 4) == []
    assert h.copied("La durée toute pure ?", "La durée toute pure ?", runs, 4) == []


@pytest.mark.parametrize(
    ("served", "version"),
    [
        (set(), "v4"),
        ({"expects"}, "v5"),
        ({"hypothesis"}, "v6"),
        ({"hypothesis", "answer"}, "v7"),
        ({"hypothesis", "answer", "starts"}, "v8"),
        ({"hypothesis", "answer", "starts"}, "v9"),
        ({"hypothesis", "answer", "starts"}, "v10"),
    ],
)
def test_each_version_runs_only_on_its_own_server(monkeypatch, served, version):
    async def fields():
        return served | {"question", "types"}

    monkeypatch.setattr(h, "_trace_fields", fields)
    h.check_server(version)
    h.check_server("v3")  # opens no trace
    for other in (v for v in h.TRACED if h.FIELDS[v] != h.FIELDS[version]):
        with pytest.raises(SystemExit):
            h.check_server(other)


@pytest.mark.parametrize("field", ["expects", "hypothesis"])
def test_a_trace_page_shows_the_claim_under_either_name(field):
    root = {"id": "q0", "parent": None, "kind": "question", "text": "Q ?", field: "Un manque."}
    trace = {"question": "Q ?", "types": [2], "questions": [root], "relations": [], "moves": [],
             "stop": {"reason": "natural", "note": "Fini."}}  # fmt: skip
    assert "*Hypothèse* : Un manque." in h.trace_page(trace)


def test_a_trace_page_shows_the_last_verdict():
    root = {"id": "q0", "parent": None, "kind": "question", "text": "Q ?", "hypothesis": "Oui."}
    moves = [
        {"id": f"m{n}", "kind": "astonishment", "note": "Étonnant.", "verdicts": [
            {"question": "q0", "verdict": v, "rests_on": [{"passage": P1, "quote": "la durée"}]}]}
        for n, v in enumerate(["open", "partly"], 1)
    ]  # fmt: skip
    trace = {"question": "Q ?", "types": [2], "questions": [root], "relations": [], "moves": moves,
             "stop": {"reason": "natural", "note": "Fini."}}  # fmt: skip
    page = h.trace_page(trace)
    assert "*Hypothèse* (confirmée en partie) : Oui." in page
    assert f"« la durée » [{P1}]" in page


def test_two_readings_need_each_a_support_already_read():
    texts = {P1: ["La vie est une création."], P2: ["La durée toute pure."]}
    good = (
        f"Première lecture : créer, « La vie est une création » [{P1}]. Seconde lecture : durer, "
        "trois groupes (c4). Ce qui les départagerait : un passage qui joint les deux."
    )
    assert h.two_readings("La vie crée. Réfutée par un passage qui le nie.") is None
    assert h.unsupported(good, texts) == []
    assert h.unsupported(good.replace(f" [{P1}]", f", {P1}"), texts) == []
    bare = good.replace(", trois groupes (c4)", "")
    assert h.unsupported(bare, texts) == ["second reading: no words nor result given for it"]
    assert len(h.unsupported(good, {})) == 1  # quoted before it was read
    silent = good.removesuffix(" un passage qui joint les deux.").removesuffix(" :")
    assert h.unsupported(silent, texts) == ["nothing said of what would decide"]


def test_readings_are_judged_on_what_was_read_before_the_question():
    asked = {"id": "q1", "hypothesis": f"Première lecture : « La vie est une création » [{P1}]. "
             "Seconde lecture : c2. Ce qui trancherait : un autre passage."}  # fmt: skip
    wrote_it = {"tool": "write_trace", "input": {"questions": [asked]}, "text": "{}"}
    found = {"passages": [{"passage_id": P1, "text": "La vie est une création.", "start_word": 0}]}
    read = {"tool": "search", "input": {}, "text": json.dumps(found)}
    assert h.alternatives([read, wrote_it]) == {"q1": []}
    assert len(h.alternatives([wrote_it, read])["q1"]) == 1


def test_trees_show_the_questions_alone():
    def q(qid, parent, text, **more):
        return {"id": qid, "parent": parent, "text": text, "hypothesis": "Oui.", **more}

    tree = [q("q0", None, "Tout ?"), q("q1", "q0", "Un ?"), q("q2", "q0", "Deux ?"),
            q("q3", "q1", "Trois ?", work="1907_EC")]  # fmt: skip
    trace = {"questions": tree, "moves": []}
    assert h.questions_alone(trace) == "- Un ?\n  - Trois ?\n- Deux ?"

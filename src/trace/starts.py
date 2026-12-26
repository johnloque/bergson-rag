"""What a question starts from, told for a display: a passage, a result of a lexical tool, or a
conclusion of the inquiry (dec-every-sub-question-says-what-it-starts-from). Read from the `raises`
move that creates the question. The trace says that it was there before the question and that the
agent names it, not that it was its cause."""

from __future__ import annotations

from collections.abc import Mapping


def result_point(ref: dict, call: dict | None) -> dict:
    """What a lexical call gave, as named by `ref`, with the counts that say it."""
    point = {"kind": "result", **ref}
    if call is None:  # a call of an earlier message of the thread
        return point
    result = call.get("result") or {}
    asked = [call["arguments"].get("term"), *(call["arguments"].get("terms") or ())]
    point |= {"tool": call["tool"], "terms": [t for t in asked if t]}
    if mode := call["arguments"].get("mode"):
        point["mode"] = mode
    works = result.get("works") or ()
    counts = works if isinstance(works, dict) else {w["work_id"]: w["occurrences"] for w in works}
    if "occurrences" in result:
        point["total"] = result["occurrences"]
    if "work" in ref:
        point["count"] = counts.get(ref["work"], 0)
    elif "group" in ref:
        groups = result.get("groups") or ()
        if ref["group"] <= len(groups):
            point["count"] = groups[ref["group"] - 1].get("occurrences")
    elif "word" not in ref and counts:
        point["count"] = len(counts)  # of works
    return point


def points(
    move: dict,
    moves: Mapping[str, dict],
    relations: Mapping[str, dict],
    calls: Mapping[str, dict],
) -> list[dict]:
    """One since format 3; older traces may give several, or a conclusion no longer at hand."""
    found = []
    for ref in move.get("rests_on") or ():
        if isinstance(ref, dict):
            is_result = "call" in ref
            found.append(
                result_point(ref, calls.get(ref["call"]))
                if is_result
                else {"kind": "passage", "passage": ref["passage"], "quote": ref["quote"]}
            )
        elif relation := relations.get(ref):
            passage, quote = relation["passage"], relation["quote"]
            found.append({"kind": "passage", "passage": passage, "quote": quote})
        elif not ref.startswith("r"):  # a relation not told yet, in a draft, is left out
            point = {"kind": "conclusion", "move": ref}
            if known := moves.get(ref):
                on = [s["passage"] for s in known.get("rests_on") or () if isinstance(s, dict)]
                point |= {"of": known["kind"], "note": known["note"], "on": list(dict.fromkeys(on))}
                if known.get("question"):
                    point["question"] = known["question"]
            found.append(point)
    return found


def same_place(point: dict) -> tuple:
    return tuple(point.get(k) for k in ("kind", "passage", "call", "word", "work", "group", "move"))


def shared(starts: Mapping[str, dict]) -> dict[str, list[str]]:
    """Per question, the others that start from the same thing."""
    places = {q: {same_place(p) for p in s["points"]} for q, s in starts.items()}
    return {q: [o for o in places if o != q and places[o] & mine] for q, mine in places.items()}


def starts(trace: dict) -> dict[str, dict]:
    """Per question that says it, what it starts from and why. A question left out did not record
    it, which does not say that it came from nowhere."""
    by_id = [
        {item["id"]: item for item in trace.get(part, ())}
        for part in ("moves", "relations", "calls")
    ]
    found = {
        m["creates"]: {"note": m["note"], "points": points(m, *by_id)}
        for m in trace["moves"]
        if m["kind"] == "raises" and m.get("creates")
    }
    others = shared(found)
    return {q: {**start, "shared": others[q]} for q, start in found.items()}

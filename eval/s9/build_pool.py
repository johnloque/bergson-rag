"""Spike S9, step 1: the pool of passages of each pilot question, from search and co-occurrence.

Needs the MCP server over HTTP on port 8200. Writes eval/s9/pool.yaml (ids, queries and what was
cut) and eval/s9/input_<question>.md (whole passages: ignored by git).

    uv run --group mcp python -m eval.s9.build_pool
"""

from __future__ import annotations

import asyncio
from collections import Counter

import yaml
from mcp import Client

from eval.s9.corpus import S9, content_lemmas, neighbours, passages, sentences, work
from eval.s9.links import cue, holds, query_key

URL = "http://127.0.0.1:8200/mcp"
CAP = 40
# The question as typed, then one pass of sub-questions (dissect skill); pairs of its main words.
PLAN = {
    "C01": {
        "searches": [
            "la mémoire pure, souvenir virtuel qui s'actualise en perception",
            "le possible est le mirage du présent dans le passé, le réel se fait possible",
            "la vie comme virtualité qui se divise et s'actualise en tendances divergentes",
            "différence entre le virtuel et le possible, réalisation et actualisation",
        ],
        "pairs": ["virtuel possible", "virtuel actuel", "virtuel réel", "possible réel",
                  "possible actuel", "virtuel souvenir", "virtuel tendance", "possible création"],
    },
    "C02": {
        "searches": [
            "faux problèmes, problèmes mal posés, pseudo-problèmes en métaphysique",
            "l'idée de néant, pourquoi y a-t-il quelque chose plutôt que rien",
            "l'idée de désordre est l'absence d'un ordre que l'on ne cherchait pas",
            "le problème de la liberté naît d'une confusion de la durée avec l'étendue",
        ],
        "pairs": ["problème illusion", "problème confusion", "problème liberté", "néant être",
                  "néant réel", "désordre ordre", "possible réel", "liberté espace",
                  "néant désordre", "problème néant"],
    },
    "C10": {
        "searches": [
            "du mécanique plaqué sur du vivant, raideur du personnage comique",
            "l'habitude motrice, mémoire du corps, mécanismes montés dans l'organisme",
            "l'obligation morale comme habitude, le tout de l'obligation",
            "automatisme et conscience, la liberté étouffée par l'habitude",
        ],
        "pairs": ["raideur vie", "raideur comique", "automatisme vie", "automatisme habitude",
                  "automatisme conscience", "habitude obligation", "habitude mémoire",
                  "habitude mécanisme", "mécanique vivant", "obligation instinct"],
    },
}  # fmt: skip


async def search(queries: list[str]) -> list[list[str]]:
    out = []
    async with Client(URL) as client:
        for query in queries:
            result = await client.call_tool("search", {"queries": [{"query": query}], "k": 10})
            assert not result.is_error, result.content
            out.append([r["passage_id"] for r in result.structured_content["passages"]])
    return out


def cooccurrences(pairs: list[str], split: dict[str, list]) -> list[list[str]]:
    """For each pair, its passages by number of sentences holding both words, those with a cue
    counting double; works in turn, so that no work fills the list."""
    out = []
    for pair in pairs:
        a, b = (query_key(w) for w in pair.split())
        score = Counter()
        for p, items in split.items():
            for sentence, lemmas in items:
                if holds(a, lemmas) and holds(b, lemmas):
                    score[p] += 2 if cue(sentence)[1] else 1
        rank, per_work = [], Counter()
        for p, n in score.most_common():
            rank.append((per_work[work(p)], -n, p))
            per_work[work(p)] += 1
        out.append([p for *_, p in sorted(rank)])
    return out


def interleave(lists: list[list[str]]) -> list[str]:
    depth = max(map(len, lists), default=0)
    return list(dict.fromkeys(x[i] for i in range(depth) for x in lists if i < len(x)))


def render(ids: list[str]) -> str:
    texts = passages()
    out = ["# Extract only from the PASSAGE; the neighbours serve to resolve anaphora.", ""]
    for p in ids:
        before, after = neighbours(p)
        out += [f"## {p}", ""]
        if before:
            out += [f"PREVIOUS ({before}): {texts[before]}", ""]
        out += [f"PASSAGE ({p}): {texts[p]}", ""]
        if after:
            out += [f"NEXT ({after}): {texts[after]}", ""]
    return "\n".join(out)


def main() -> None:
    questions = yaml.safe_load((S9 / "questions.yaml").read_text(encoding="utf-8"))["questions"]
    typed = {q["id"]: q["question"] for q in questions}
    split = {p: [(s, content_lemmas(s)) for s in sentences(t)] for p, t in passages().items()}
    out, assigned = {}, set()
    for qid, plan in PLAN.items():
        found = interleave(asyncio.run(search([typed[qid], *plan["searches"]])))
        by_words = interleave(cooccurrences(plan["pairs"], split))
        both = [p for p in found if p in set(by_words)]
        rest = interleave([[p for p in found if p not in both],
                           [p for p in by_words if p not in both]])  # fmt: skip
        kept = (both + rest)[:CAP]
        out[qid] = {
            "searches": [typed[qid], *plan["searches"]],
            "pairs": plan["pairs"],
            "counts": {
                "search": len(found),
                "cooccurrence": len(by_words),
                "both": len(both),
                "kept_from_search_only": len(set(kept) & set(found) - set(both)),
                "kept_from_cooccurrence_only": len(set(kept) - set(found)),
            },  # fmt: skip
            "cut_from_search": [p for p in found if p not in kept],
            "passages": kept,
        }
        todo = [p for p in kept if p not in assigned]
        assigned |= set(todo)
        (S9 / f"input_{qid}.md").write_text(render(sorted(todo)), encoding="utf-8")
        print(qid, out[qid]["counts"], "to extract:", len(todo), dict(Counter(map(work, kept))))
    text = yaml.safe_dump({"questions": out}, allow_unicode=True, sort_keys=False, width=110)
    (S9 / "pool.yaml").write_text("# Written by eval/s9/build_pool.py\n" + text, encoding="utf-8")


if __name__ == "__main__":
    main()

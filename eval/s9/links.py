"""Spike S9: the two link tools compared by the pilot, with the same form of answer.

`cooc` (condition 2, no LLM): sentences of the pool holding both words, with a contrast or likeness
cue when there is one; the partners of a word are ranked by their specificity over the whole corpus
(log-likelihood G2, since the rerun; by raw frequency in the pilot).
`graph` (condition 3): the evidence lines of the v2 extraction, grouped by lemma. Both also
give the mentions of each word by work. Quotes and links come from the same pool of passages
(eval/s9/pool.yaml), so the pilot tests splitting and grouping, not discovery.
"""

from __future__ import annotations

import json
import math
import re
from collections import Counter, defaultdict
from functools import cache
from itertools import combinations

import yaml

from eval.s9.corpus import S9, content_lemmas, lemma, passages, sentences, tokens, work

# Cues of the runbook, with the missed « d'une part » and close forms; likeness cues from the
# annotation guide, so that condition 2 can answer C10 too. Set before any answer was seen.
CONTRAST = re.compile(
    r"tandis que|au contraire|différen[ct]|diffèr|distin(?:gu|ct)|oppos|invers|contraire"
    r"|d'une part|d'autre part|au lieu d|non pas|sens contraire|démarcation|antagonis",
    re.I,
)
LIKENESS = re.compile(
    r"c'est-à-dire|revient au même|autrement dit|analog|ressembl|de même|parenté|voisin|se rattache"
    r"|identi(?:que|té|fi)|confond|comme si|semblable|assimil",
    re.I,
)
# Fillers, never offered as partners of a word in condition 2.
FILLERS = set(
    "autre chose point pouvoir fois cas manière même tout seul certain propre côté".split()
)
MAX_LINKS = 24
MAX_QUOTE = 320


@cache
def pool() -> list[str]:
    data = yaml.safe_load((S9 / "pool.yaml").read_text(encoding="utf-8"))
    return list(dict.fromkeys(p for q in data["questions"].values() for p in q["passages"]))


def query_key(words: str) -> tuple[str, ...]:
    return tuple(content_lemmas(words)) or (lemma(words)[0],)


def holds(key: tuple[str, ...], lemmas: list[str]) -> bool:
    return all(k in lemmas for k in key)


@cache
def pool_sentences() -> list[tuple[str, str, list[str]]]:
    return [(p, s, content_lemmas(s)) for p in pool() for s in sentences(passages()[p])]


def mentions(words: str) -> dict:
    key = query_key(words)
    found = [p for p in pool() if holds(key, content_lemmas(passages()[p]))]
    return {"passages": len(found), "by_work": dict(Counter(map(work, found))), "ids": found[:40]}


def shorten(sentence: str, *keys: tuple[str, ...]) -> str:
    if len(sentence) <= MAX_QUOTE:
        return sentence
    places = [m.start() for m in re.finditer(r"[^\W\d_]+", sentence)
              if any(lemma(m.group())[0] in k for k in keys)]  # fmt: skip
    start = max(0, min(places, default=0) - 60)
    start = sentence.find(" ", start) + 1 if start else 0
    cut = sentence[start : start + MAX_QUOTE]
    return cut[: cut.rfind(" ")]  # still verbatim


def cue(sentence: str) -> tuple[str, str | None]:
    if m := CONTRAST.search(sentence):
        return "contraste", m.group()
    if m := LIKENESS.search(sentence):
        return "rapprochement", m.group()
    return "sans indice", None


def cooc(*words: str) -> dict:
    """One word: its specific partners. Several: every pair, observed and expected."""
    if len(words) == 1:
        partners = specific_partners(words[0])
        keys = {x["word"]: (x["word"],) for x in partners}
        return answer(words, {"partners": partners}, [sentence_links(words[0], keys)])
    pairs, groups = [], []
    for a, b in combinations(words, 2):
        pairs.append({"pair": [a, b], **specificity(query_key(a), query_key(b))})
        groups.append(sentence_links(a, {b: query_key(b)}))
    return answer(words, {"pairs": pairs}, groups)


def sentence_links(first: str, others: dict[str, tuple[str, ...]]) -> list[dict]:
    """Sentences of the pool holding `first` and at least one of the others, each given once."""
    a, links = query_key(first), []
    for p, s, lemmas in pool_sentences():
        found = [w for w, key in others.items() if holds(a, lemmas) and holds(key, lemmas)]
        if not found:
            continue
        mode, indice = cue(s)
        links.append({"mode": mode, "from": first, "to": ", ".join(found), "work": work(p),
                      "passage": p, "quote": shorten(s, a, *(others[w] for w in found)),
                      "locuteur": None, "indice": indice, "status": "computed"})  # fmt: skip
    return links


# --- specificity, over every sentence of the corpus -----------------------------------------------


@cache
def corpus_sentences() -> list[tuple[str, frozenset[str]]]:
    return [(work(p), frozenset(content_lemmas(s)))
            for p, text in passages().items() for s in sentences(text)]  # fmt: skip


@cache
def containing(key: tuple[str, ...]) -> frozenset[int]:
    return frozenset(i for i, (_, ls) in enumerate(corpus_sentences()) if holds(key, ls))


def g2(both: int, a: int, b: int, n: int) -> float:
    """Log-likelihood of the 2 x 2 table of sentences with and without each word."""
    observed = [both, a - both, b - both, n - a - b + both]
    expected = [a * b / n, a * (n - b) / n, (n - a) * b / n, (n - a) * (n - b) / n]
    return 2 * sum(o * math.log(o / e) for o, e in zip(observed, expected, strict=True) if o)


def specificity(a: tuple[str, ...], b: tuple[str, ...]) -> dict:
    """Sentences of the corpus holding both, against what chance would give."""
    in_a, in_b, n = containing(a), containing(b), len(corpus_sentences())
    both = in_a & in_b
    expected = len(in_a) * len(in_b) / n
    return {
        "observed": len(both),
        "expected": round(expected, 1),
        # Negative when the words meet less often than chance would have it.
        "G2": round(math.copysign(g2(len(both), len(in_a), len(in_b), n), len(both) - expected), 1),
        "by_work": dict(Counter(corpus_sentences()[i][0] for i in sorted(both))),
    }


def specific_partners(word: str, size: int = 15) -> list[dict]:
    key = query_key(word)
    seen = Counter(x for i in containing(key) for x in corpus_sentences()[i][1] - set(key)
                   if noun_or_adjective(x))  # fmt: skip
    found = [{"word": x, **specificity(key, (x,))} for x, k in seen.items() if k >= 3]
    return sorted((x for x in found if x["G2"] > 0), key=lambda x: -x["G2"])[:size]


@cache
def noun_or_adjective(word: str) -> bool:
    return lemma(word)[1] in {"NOUN", "ADJ"} and len(word) > 3 and word not in FILLERS


# --- graph ----------------------------------------------------------------------------------------


@cache
def evidence() -> list[dict]:
    raw = (S9 / "run-pilot" / "evidence.jsonl").read_text(encoding="utf-8")
    lines = [json.loads(x) for x in raw.splitlines()]
    for line in lines:
        # Agreed on 2026-12-16: attested = explicit cue and two agreeing runs.
        both = len(line["runs"]) == 2 and line["indice"]
        line["status"] = "attested" if both else "suggested"
        for side in ("from", "to"):
            end = line[side]
            words = end.get("antecedent", {}).get("words") or end.get("words", "")
            end["key"] = tuple(content_lemmas(words))
    return lines


def graph(*words: str) -> dict:
    """One word: its evidence lines. Several: the lines that join each pair. Attested first."""
    nodes = {w: node_kind(query_key(w)) for w in words}
    if len(words) == 1:
        links = evidence_links(words[0])
        return answer(words, {"nodes": nodes, "partners": graph_partners(words[0])}, [links])
    pairs, groups = [], []
    for a, b in combinations(words, 2):
        links = evidence_links(a, b)
        by_mode = {m: dict(Counter(x["work"] for x in links if x["mode"] == m))
                   for m in dict.fromkeys(x["mode"] for x in links)}  # fmt: skip
        pairs.append({"pair": [a, b], "links": len(links), "by_mode_and_work": by_mode})
        groups.append(links)
    return answer(words, {"nodes": nodes, "pairs": pairs}, groups)


def evidence_links(first: str, second: str | None = None) -> list[dict]:
    a, b = query_key(first), query_key(second) if second else None
    links = []
    for line in evidence():
        sides = [line["from"], line["to"]]
        for end, other in (sides, sides[::-1]):
            if not (end["key"] and holds(a, list(end["key"]))):
                continue
            if b and not holds(b, list(other["key"])):
                continue
            links.append({
                "mode": line["relation"] + (f"/{line['mode']}" if line["mode"] else ""),
                "from": line["from"].get("words", "(le passage)"),
                "to": line["to"].get("words", "(le passage)"),
                "work": work(line["passage"]), "passage": line["passage"], "quote": line["quote"],
                "locuteur": line["locuteur"], "indice": line["indice"], "status": line["status"],
                "exact": end["key"] == a,
            })  # fmt: skip
            break
    links.sort(key=lambda x: (not x.pop("exact"), x["status"] != "attested"))
    return links


def graph_partners(word: str, size: int = 15) -> list[dict]:
    """Ends joined to the word by `affinite`, grouped by lemma, with modes and works."""
    a, found = query_key(word), defaultdict(list)
    for line in evidence():
        if line["relation"] == "affinite":
            sides = [line["from"], line["to"]]
            for end, other in (sides, sides[::-1]):
                if end["key"] and other["key"] and holds(a, list(end["key"])):
                    found[other["key"]].append((other["words"], line))
                    break
    ranked = sorted(found.values(), key=lambda x: -len(x))[:size]
    return [{"word": x[0][0], "links": len(x), "modes": dict(Counter(i["mode"] for _, i in x)),
             "by_work": dict(Counter(work(i["passage"]) for _, i in x))}
            for x in ranked]  # fmt: skip


@cache
def salient_nouns() -> dict[str, list[str]]:
    """Noun -> sections where it is salient: a >= 5, G2 >= 50, rate ratio >= 3."""
    counts = {s: Counter(lemma(t["text"])[0] for t in ts if t["pos"] == "NOUN")
              for s, ts in tokens().items()}  # fmt: skip
    total = sum(counts.values(), Counter())
    size = sum(total.values())
    out = defaultdict(list)
    for section, c in counts.items():
        n, m = sum(c.values()), size - sum(c.values())
        for noun, a in c.items():
            b = total[noun] - a
            if a < 5 or (b and (a / n) / (b / m) < 3):
                continue
            ea, eb = n * (a + b) / (n + m), m * (a + b) / (n + m)
            if 2 * (a * math.log(a / ea) + (b * math.log(b / eb) if b else 0)) >= 50:
                out[noun].append(section)
    return dict(out)


def node_kind(key: tuple[str, ...]) -> str:
    for line in evidence():
        if line["relation"] == "affinite" or line["mode"] == "definition":
            if key in (line["from"].get("key"), line["to"].get("key")):
                return "defined or related by a passage"
    if len(key) == 1 and key[0] in salient_nouns():
        return "salient noun, no relation of its own"
    return "no node; ends that contain the word are shown"


def answer(words: tuple[str, ...], head: dict, groups: list[list[dict]]) -> dict:
    """Same form for both tools. The links shown are shared out between the pairs."""
    links = [x for group in groups for x in group]
    filled = [g for g in groups if g]
    share = max(3, MAX_LINKS // max(1, len(filled)))
    shown = [x for g in filled for x in spread(g)[:share]]
    return {
        "mentions": {w: mentions(w) for w in words},
        **head,
        "links_by_mode_and_work": {
            mode: dict(Counter(x["work"] for x in links if x["mode"] == mode))
            for mode in dict.fromkeys(x["mode"] for x in links)
        },
        "links": shown,
        "links_not_shown": len(links) - len(shown),
    }


def spread(links: list[dict]) -> list[dict]:
    """At most MAX_LINKS, taking works in turn so that one work does not fill the answer; links
    with a cue first."""
    out = []
    ranked = sorted(links, key=lambda x: x["mode"] == "sans indice")
    for cued in (True, False):
        by_work = defaultdict(list)
        for x in ranked:
            if (x["mode"] != "sans indice") is cued:
                by_work[x["work"]].append(x)
        while any(by_work.values()):
            out += [by_work[w].pop(0) for w in sorted(by_work) if by_work[w]]
    return out[:MAX_LINKS]

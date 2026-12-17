"""Spike S4: carry the user's verdicts on runs claude-1 and claude-2 (schema v1) over to schema v2.

Reads the verdicts in the two reviewed sheets and writes eval/s4/verdicts_v2.jsonl:

- `use: gold`: a v2 evidence line with its verdict. `recheck` says why the user should see it again.
- `use: weight`: a v1 `porte_sur`, a sanity check for the weight of computed mentions of terms.
- `use: archived`: no v2 equivalent, with the reason.

`origin` names the sheet and line; `origin: manque` marks what the user noted as missing.

    uv run python eval/s4/convert_v1.py
"""

from __future__ import annotations

import json
import re
from collections import Counter

from review import S4, check, load_texts

SHEETS = {"claude-1": "review_claude-1.md", "claude-2": "review_claude-2_11-20.md"}
PASSAGE = {"type": "Passage"}


def end(kind: str, words: str) -> dict:
    return {"type": kind, "words": words}


def affinity(mode: str, a: str, b: str, **extra) -> dict:
    ends = {"from": end("Terme", a), "to": end("Terme", b)}
    return {"relation": "affinite", "mode": mode, **ends, **extra}


def defines(words: str) -> dict:
    return {**mentions("Terme", words), "mode": "definition"}


def image(extract: str, words: str) -> dict:
    return {"relation": "illustre", "from": end("Extrait", extract), "to": end("Terme", words)}


def mentions(kind: str, words: str, **extra) -> dict:
    ends = {"from": PASSAGE, "to": end(kind, words)}
    return {"relation": "mentionne", "mode": "simple", **ends, **extra}


HUMAN = "le cerveau de l'homme"
ANIMAL = "celui des animaux"
KANT = "notre science est toute relative et notre métaphysique tout artificielle"
THESIS = "illustrated a thesis of the author, no longer extracted"
ARGUMENT = "arguments are no longer extracted"

# (run, line numbers in the sheet) -> v2 line. `quote` replaces the v1 quote if needed.
GOLD = {
    ("claude-1", (1,)): affinity("parente", "dépersonnalisation", "fausse reconnaissance"),
    ("claude-1", (2,)): defines("fausse reconnaissance"),
    ("claude-1", (3,)): defines("inclination"),
    ("claude-1", (12, 13)): affinity(
        "difference",
        HUMAN,
        ANIMAL,
        quote=f"d'une comparaison entre {HUMAN} et {ANIMAL}. La différence parait d'abord n'être "
        "qu'une différence de volume et de complexité. Mais il doit y avoir bien autre chose",
        recheck="ends now copy the passage",
    ),
    ("claude-1", (23,)): mentions("Personne", "Lorentz"),
    ("claude-1", (26, 27)): affinity("difference", "intuition", "analyse"),
    ("claude-1", (28,)): defines("élément"),
    ("claude-1", (29,)): affinity("identite", "mobilité", "durée"),
    ("claude-1", (32,)): {
        "relation": "questionne",
        "mode": "posee",
        "from": PASSAGE,
        "to": end("Extrait", "prédire avec certitude le choix que Pierre a fait"),
        "recheck": "the question was reworded in v1, it now copies the passage",
    },
    ("claude-2", (1, 2)): affinity("difference", "mécanismes moteurs", "images-souvenirs"),
    ("claude-2", (3,)): defines("association des idées"),
    ("claude-2", (5,)): image("les harmoniques du son fondamental", "fantaisie comique"),
    ("claude-2", (8,)): image("faire une machine", "fabrication"),
    ("claude-2", (10,)): defines("aphasies"),
    ("claude-2", (11,)): image("clichés photographiques", "souvenirs"),
    ("claude-2", (12,)): mentions("Doctrine", "doctrine paralléliste"),
    ("claude-2", (15,)): image("roulette", "superstition"),
    ("claude-2", (16,)): defines("veine"),
    ("claude-2", (17,)): mentions("Personne", "Kant"),
    ("claude-2", (18,)): {
        "relation": "attribue",
        "from": end("Extrait", KANT),
        "to": end("Personne", "Kant"),
        "rapporte": "Kant",
    },
    ("claude-2", (19,)): mentions("Doctrine", "critique kantienne"),
}

# Noted by the user under "Manque", hence without a v1 line.
MISSING = [
    {
        **image("disques phonographiques", "souvenirs"),
        "passage": "bergson_1919_ES_s3_p12",
        "quote": "disques phonographiques qui enregistreraient des vibrations sonores",
        "locuteur": "rapporte",
        "indice": "on a pu",
    },
]

ARCHIVED = {
    ("claude-1", 6): THESIS,
    ("claude-1", 7): "« reconnaissance auditive » is not in the passage",
    ("claude-1", 9): ARGUMENT,
    ("claude-1", 10): ARGUMENT,
    ("claude-1", 14): "void verdict: label cut by unquoted YAML",
    ("claude-1", 15): "void verdict: label cut by unquoted YAML",
    ("claude-1", 16): ARGUMENT,
    ("claude-1", 17): ARGUMENT,
    ("claude-1", 18): THESIS,
    ("claude-1", 19): "« élan » for « élan vital » is a variant, left to the grouping by script",
    ("claude-1", 25): "followers of a cult, too marginal for a Doctrine (user, 2026-12-16)",
    ("claude-1", 33): "illustrated a question, no term named in the passage",
}


def read_sheet(run: str) -> dict[int, dict]:
    """Number -> passage, v1 relation, target, quote, locuteur, cue and verdict."""
    out, passage = {}, None
    sheet = (S4 / SHEETS[run]).read_text(encoding="utf-8")
    for block in re.split(r"\n(?=## |\*\*\d+\.\*\* )", sheet):
        if block.startswith("## "):
            passage = block.split("\n")[0][3:].strip()
        if not (found := re.match(r"\*\*(\d+)\.\*\* .*?\*\*(\w+)\*\*(.*)", block)):
            continue
        cue = re.search(r"^- Locuteur : .*?indice « (.*?) »", block, re.M)
        out[int(found[1])] = {
            "passage": passage,
            "relation": found[2],
            "target": re.search(r"« (.*) »", found[3])[1] if "«" in found[3] else None,
            "quote": re.search(r"^- (?:Citation|Définition citée) : « (.*) »$", block, re.M)[1],
            "locuteur": re.search(r"^- Locuteur : (\w+)", block, re.M)[1],
            "indice": cue[1] if cue else None,
            "verdict": re.search(r"^- Verdict :[ ]*(\w*)", block, re.M)[1],
        }
    return out


def main() -> None:
    texts = load_texts()
    sheets = {run: read_sheet(run) for run in SHEETS}
    done, out = set(), []
    for (run, numbers), line in GOLD.items():
        old = [sheets[run][n] for n in numbers]
        verdicts = {x["verdict"] for x in old}
        assert len(verdicts) == 1 and "" not in verdicts, (run, numbers, verdicts)
        kept = {k: old[0][k] for k in ("passage", "quote", "locuteur", "indice")}
        origin = f"{run}:{'+'.join(map(str, numbers))}"
        out.append({"use": "gold", "verdict": verdicts.pop(), "origin": origin, **kept, **line})
        done |= {(run, n) for n in numbers}
    out += [{"use": "gold", "verdict": "ok", "origin": "manque", **line} for line in MISSING]
    for (run, n), reason in ARCHIVED.items():
        old = sheets[run][n]
        out.append({"use": "archived", "origin": f"{run}:{n}", "reason": reason, **old})
        done.add((run, n))
    for run, sheet in sheets.items():
        for n, old in sheet.items():
            if (run, n) in done or not old["verdict"]:
                continue
            assert old["relation"] == "porte_sur", (run, n)
            named = old["target"].casefold() in texts[old["passage"]].casefold()
            out.append({"use": "weight", "origin": f"{run}:{n}", "named": named, **old})
            done.add((run, n))
    judged = {(run, n) for run, sheet in sheets.items() for n, x in sheet.items() if x["verdict"]}
    assert done == judged, done ^ judged
    for line in out:
        if line["use"] == "gold" and (problems := check(line, texts)):
            raise SystemExit(f"{line['origin']}: {'; '.join(problems)}")
    path = S4 / "verdicts_v2.jsonl"
    rows = [json.dumps(x, ensure_ascii=False) + "\n" for x in out]
    path.write_text("".join(rows), encoding="utf-8")
    print(f"{len(judged)} verdicts ->", dict(Counter((x["use"], x["verdict"]) for x in out)))
    print("to recheck:", [x["origin"] for x in out if x.get("recheck")])
    print("weight, term not named:", [x["origin"] for x in out if x.get("named") is False])


if __name__ == "__main__":
    main()

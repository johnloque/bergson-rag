"""Spike S4: check an extraction run against schema v2 and write the user's review sheet.

Checks, per evidence line: extracted relation, mode allowed by the schema, ends of the right types,
every end and quote made of words of the passage, the two ends of `affinite` of the same type, valid
locuteur. Writes eval/s4/review_<run>.md, grouped by passage, with a verdict field per line. An
existing sheet is never overwritten: it may hold the user's verdicts.

Runs claude-1 and claude-2 follow schema v1: their verdicts are converted by convert_v1.py.

    uv run python eval/s4/review.py claude-3 --passages 21-40
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
S4 = ROOT / "eval" / "s4"
SCHEMA = yaml.safe_load((ROOT / "knowledge" / "schema.yaml").read_text(encoding="utf-8"))
PARAGRAPHS = ROOT / "data" / "processed" / "paragraphs"
LOCUTEURS = set(SCHEMA["evidence"]["locuteur"])
TYPE_NAMES = {"Oeuvre": "Œuvre"}


def load_texts() -> dict[str, str]:
    return {
        p["paragraph_id"]: p["text"]
        for path in PARAGRAPHS.glob("*.json")
        for p in json.loads(path.read_text(encoding="utf-8"))
    }


def check(line: dict, texts: dict[str, str]) -> list[str]:
    """Return the problems of one evidence line (empty when valid)."""
    relation = SCHEMA["relations"].get(line["relation"])
    if relation is None or relation["source"] != "text":
        return [f"{line['relation']} is not an extracted relation"]
    if line["passage"] not in texts:
        return [f"unknown passage {line['passage']}"]
    problems = []
    text = texts[line["passage"]]
    modes = relation.get("attributes", {}).get("mode", [None])
    if line.get("mode") not in modes:
        problems.append(f"mode {line.get('mode')} not in {modes}")
    targets = relation.get("mode_range", {}).get(line.get("mode"), relation["range"])
    for side, allowed in (("from", relation["domain"]), ("to", targets)):
        end = line[side]
        if end["type"] not in allowed:
            problems.append(f"{end['type']} not allowed as `{side}` of {line['relation']}")
        if end["type"] == "Passage":
            continue
        if not end.get("words") or end["words"] not in text:
            problems.append(f"`{side}` is not made of words of the passage: {end.get('words')}")
        if antecedent := end.get("antecedent"):
            if antecedent["words"] not in texts.get(antecedent["passage"], ""):
                problems.append(f"antecedent of `{side}` not verbatim")
    if relation.get("same_type") and line["from"]["type"] != line["to"]["type"]:
        problems.append("ends of different types")
    if line["quote"] not in text:
        problems.append("quote not verbatim")
    if line["locuteur"] not in LOCUTEURS:
        problems.append(f"locuteur {line['locuteur']}")
    if line["locuteur"] == "rapporte" and not line.get("rapporte") and not line.get("indice"):
        problems.append("reported view without holder or cue")
    return problems


def label(end: dict) -> str:
    if end["type"] == "Passage":
        return "le passage"
    words = f"{TYPE_NAMES.get(end['type'], end['type'])} « {end['words']} »"
    if antecedent := end.get("antecedent"):
        words += f" (= « {antecedent['words']} »)"
    return words


def render(run: str, lines: list[dict], texts: dict[str, str], order: list[str]) -> str:
    out = [
        f"# Spike S4 : revue de l'extraction {run}",
        "",
        "Après chaque `Verdict :`, écrire `ok`, `faux` (la relation ne tient pas)",
        "ou `corriger : …` (bonne idée, mais type, extrémité, locuteur ou mode à changer).",
        "Sous `Manque :`, noter les relations absentes du passage.",
        "",
    ]
    by_passage: dict[str, list[dict]] = {}
    for line in lines:
        by_passage.setdefault(line["passage"], []).append(line)
    number = 0
    for passage in order:
        out += [f"## {passage}", "", f"> {texts[passage]}", ""]
        if passage not in by_passage:
            out += ["Aucune ligne extraite (abstention).", ""]
        for line in by_passage.get(passage, []):
            number += 1
            relation = line["relation"]
            quoted = "Définition citée" if line.get("mode") == "definition" else "Citation"
            attrs = f" ({line['mode']})" if line.get("mode") else ""
            out += [
                f"**{number}.** {label(line['from'])} **{relation}**{attrs} {label(line['to'])}",
                f"- {quoted} : « {line['quote']} »",
                f"- Locuteur : {line['locuteur']}"
                + (f" ({line['rapporte']})" if line.get("rapporte") else "")
                + (f" ; indice « {line['indice']} »" if line.get("indice") else " ; sans indice"),
                "- Verdict :",
                "",
            ]
        out += ["Manque :", ""]
    return "\n".join(out)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("run")
    parser.add_argument("--passages", help="range of the sample to review, such as 11-20")
    parser.add_argument("--check-only", action="store_true", help="validate, write no sheet")
    args = parser.parse_args()
    run_dir = S4 / f"run-{args.run}"
    raw = (run_dir / "evidence.jsonl").read_text(encoding="utf-8")
    lines = [json.loads(x) for x in raw.splitlines()]
    texts = load_texts()
    order = yaml.safe_load((S4 / "passages.yaml").read_text(encoding="utf-8"))["passages"]
    suffix = ""
    if args.passages:
        first, last = map(int, args.passages.split("-"))
        order = order[first - 1 : last]
        suffix = f"_{args.passages}"
    lines = [x for x in lines if x["passage"] in order]
    invalid = 0
    for i, line in enumerate(lines, 1):
        if problems := check(line, texts):
            invalid += 1
            print(f"line {i}: {'; '.join(problems)}")
    print(f"{len(lines)} lines, {invalid} invalid, {len({x['passage'] for x in lines})} passages")
    if args.check_only:
        return
    sheet = S4 / f"review_{args.run}{suffix}.md"
    if sheet.exists():
        raise SystemExit(f"{sheet.relative_to(ROOT)} exists, not overwritten")
    sheet.write_text(render(args.run, lines, texts, order) + "\n", encoding="utf-8")
    print("->", sheet.relative_to(ROOT))


if __name__ == "__main__":
    main()

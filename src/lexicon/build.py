"""Build the lexical index from the chunks and lemmas of the ingestion.

One row per word of the corpus: lemma, form, part of speech, passage, sentence and
position in the text. Positions are checked against the text, so a lemma file that
does not match its chunks stops the build.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import numpy as np

INDEX = Path("lexicon") / "words.npz"
SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[«\"A-ZÀ-Ý])")
_LETTER = re.compile(r"\w")
_INSIDE_EXPRESSION = re.compile(r"[\s'’-]*")  # what may separate two words of one expression


def load_passages(processed: Path) -> list[dict]:
    """Passages in corpus order. A chunk is one whole paragraph."""
    passages = []
    for path in sorted((processed / "chunks").glob("*.json")):
        for chunk in json.loads(path.read_text(encoding="utf-8")):
            [passage_id] = chunk["paragraph_ids"]
            passages.append(
                {
                    "id": passage_id,
                    "chunk": chunk["chunk_id"],
                    "work": chunk["work_id"],
                    "text": chunk["text"],
                }
            )
    return passages


def fingerprint(passages: list[dict]) -> str:
    digest = hashlib.sha256()
    for p in passages:
        digest.update(f"{p['id']}\0{p['text']}\0".encode())
    return digest.hexdigest()[:16]


def normal(form: str) -> str:
    return form.casefold().replace("’", "'")


def locate(text: str, tokens: list[dict], where: str) -> list[tuple[int, int, int, bool]]:
    """(start, end, sentence, follows) of each token; `follows` is true when only a space,
    an apostrophe or a hyphen separates it from the token before."""
    ends = [m.start() for m in SENTENCE_END.finditer(text)]
    out, position, sentence = [], 0, 0
    for i, token in enumerate(tokens):
        start = text.find(token["text"], position)
        if start < 0 or _LETTER.search(text[position:start]):
            raise ValueError(f"{where}: lemmas do not match the text, rerun scripts/build_index.py")
        follows = i > 0 and _INSIDE_EXPRESSION.fullmatch(text[position:start]) is not None
        while sentence < len(ends) and start >= ends[sentence]:
            sentence += 1
        position = start + len(token["text"])
        out.append((start, position, sentence, follows))
    return out


def corrected(tokens: list[dict]) -> list[dict]:
    """spaCy reads « l'être vivant », « le corps vivant » as verbs: 181 times in the corpus,
    of which fewer than ten are true participles."""
    out = [dict(t) for t in tokens]
    for i, token in enumerate(out):
        if normal(token["text"]) == "vivant" and token["pos"] in ("VERB", "AUX"):
            token.update(lemma="vivant", pos="ADJ")
            if i and normal(out[i - 1]["text"]) == "être":
                out[i - 1]["pos"] = "NOUN"
    return out


def build(processed: Path) -> Path:
    passages = load_passages(processed)
    lemmas = {
        chunk["chunk_id"]: chunk["tokens"]
        for path in sorted((processed / "lemmas").glob("*.json"))
        for chunk in json.loads(path.read_text(encoding="utf-8"))
    }
    words, rows, first_sentence = [], [], 0
    for number, p in enumerate(passages):
        if p["chunk"] not in lemmas:
            raise ValueError(f"{p['chunk']}: no lemmas, rerun scripts/build_index.py")
        tokens = corrected([t for t in lemmas[p["chunk"]] if _LETTER.search(t["text"])])
        places = locate(p["text"], tokens, p["id"])
        for token, (start, end, sentence, follows) in zip(tokens, places, strict=True):
            words.append((normal(token["lemma"]), normal(token["text"]), token["pos"]))
            rows.append((number, first_sentence + sentence, start, end, follows))
        first_sentence += len(SENTENCE_END.findall(p["text"])) + 1
    columns = {}
    for name, values in zip(("lemma", "form", "pos"), zip(*words, strict=True), strict=True):
        vocabulary, ids = np.unique(np.array(values), return_inverse=True)
        columns[f"{name}s"], columns[name] = vocabulary, ids.astype(np.int32)
    table = np.array(rows, dtype=np.int32)
    for i, name in enumerate(("passage", "sentence", "start", "end", "follows")):
        columns[name] = table[:, i]
    path = processed / INDEX
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(path, fingerprint=np.array(fingerprint(passages)), **columns)
    return path

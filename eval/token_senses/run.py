"""Test: do BGE-M3 token vectors sort the occurrences of « possible » by sense?

    uv run --group eval python -m eval.token_senses.run

Protocol and success rule, fixed before the run: brain exp-token-vectors-senses-of-a-word.
Writes eval/token_senses/possible_groups.jsonl (ids and offsets, no text) and
possible_review.md (short contexts).
"""

from __future__ import annotations

import json
import random
import re
import time
import tomllib
from collections import Counter
from pathlib import Path

import numpy as np
import torch
from huggingface_hub import hf_hub_download
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from transformers import AutoModel, AutoTokenizer

from eval.s9.corpus import passages, work

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
WORKS = {"1896_MM": "MM", "1907_EC": "EC", "1934_PM": "PM"}
TARGET = re.compile(r"\bpossibles?\b", re.IGNORECASE)
DETERMINER = re.compile(r"\b(le|du|au|un|des|les|ce|aux)\s+$", re.IGNORECASE)
WORD = re.compile(r"\S+")
WINDOW = 60  # words fed to the model on each side
SHOWN = 12  # words shown on each side
MODEL = "BAAI/bge-m3"


def revision() -> str:
    config = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    return config["tool"]["bergson"]["model-versions"]["bge_m3_revision"]


def occurrences() -> list[dict]:
    """Every « possible(s) » of the three works, with its context window."""
    found = []
    for pid, text in passages().items():
        if work(pid) not in WORKS:
            continue
        words = list(WORD.finditer(text))
        for m in TARGET.finditer(text):
            i = next(k for k, w in enumerate(words) if w.start() <= m.start() < w.end())
            lo, hi = max(0, i - WINDOW), min(len(words), i + WINDOW + 1)
            start, end = words[lo].start(), words[hi - 1].end()
            slo, shi = max(0, i - SHOWN), min(len(words), i + SHOWN + 1)
            found.append(
                {
                    "passage_id": pid,
                    "work": WORKS[work(pid)],
                    "start": m.start(),
                    "end": m.end(),
                    "context": text[start:end],
                    "target": (m.start() - start, m.end() - start),
                    "shown": " ".join(
                        w.group() if k != i else f"**{w.group()}**"
                        for k, w in enumerate(words[slo:shi], start=slo)
                    ),
                    "nominal": bool(DETERMINER.search(text[max(0, m.start() - 6) : m.start()])),
                }
            )
    return found


def vectors(items: list[dict]) -> tuple[np.ndarray, float, float]:
    """ColBERT vector of the target word: mean over its sub-tokens, normalized."""
    started = time.perf_counter()
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    rev = revision()
    tokenizer = AutoTokenizer.from_pretrained(MODEL, revision=rev)
    model = AutoModel.from_pretrained(MODEL, revision=rev).to(device).eval()
    state = torch.load(
        hf_hub_download(MODEL, "colbert_linear.pt", revision=rev), map_location="cpu"
    )
    head = torch.nn.Linear(state["weight"].shape[1], state["weight"].shape[0])
    head.load_state_dict(state)
    head = head.to(device).eval()
    loaded = time.perf_counter()
    out = []
    with torch.no_grad():
        for b in range(0, len(items), 16):
            batch = items[b : b + 16]
            enc = tokenizer(
                [x["context"] for x in batch],
                return_offsets_mapping=True,
                padding=True,
                truncation=True,
                max_length=512,
                return_tensors="pt",
            )
            offsets = enc.pop("offset_mapping")
            hidden = model(**{k: v.to(device) for k, v in enc.items()}).last_hidden_state
            colbert = head(hidden)
            for j, x in enumerate(batch):
                lo, hi = x["target"]
                keep = [
                    t for t, (s, e) in enumerate(offsets[j].tolist()) if e > s and s < hi and e > lo
                ]
                v = colbert[j, keep].mean(0)
                out.append(torch.nn.functional.normalize(v, dim=0).cpu().numpy())
    done = time.perf_counter()
    return np.stack(out), loaded - started, done - loaded


def main() -> None:
    items = occurrences()
    x, load_s, encode_s = vectors(items)
    scores = {
        k: silhouette_score(x, KMeans(k, n_init=10, random_state=0).fit_predict(x))
        for k in range(2, 7)
    }
    k = max(scores, key=scores.get)
    km = KMeans(k, n_init=10, random_state=0).fit(x)
    labels = km.labels_
    order = [c for c, _ in Counter(labels).most_common()]
    name = {c: "ABCDEF"[i] for i, c in enumerate(order)}

    majority = sum(
        Counter(items[i]["nominal"] for i in range(len(items)) if labels[i] == c).most_common(1)[0][
            1
        ]
        for c in order
    )
    agreement = majority / len(items)

    with (OUT / "possible_groups.jsonl").open("w", encoding="utf-8") as f:
        for it, lab in zip(items, labels, strict=True):
            row = {key: it[key] for key in ("passage_id", "work", "start", "end", "nominal")}
            f.write(json.dumps(row | {"group": name[lab]}, ensure_ascii=False) + "\n")

    rng = random.Random(0)
    lines = [
        "# « possible » dans MM, EC et PM : groupes d'occurrences par vecteurs de tokens BGE-M3",
        "",
        "Protocole et règle de réussite fixés avant le calcul : "
        "brain `exp-token-vectors-senses-of-a-word`.",
        "",
        f"- {len(items)} occurrences (MM {sum(i['work'] == 'MM' for i in items)}, "
        f"EC {sum(i['work'] == 'EC' for i in items)}, PM {sum(i['work'] == 'PM' for i in items)}).",
        f"- Temps : chargement du modèle {load_s:.0f} s, "
        f"vecteurs des {len(items)} occurrences {encode_s:.0f} s.",
        "- Silhouette par nombre de groupes : "
        + ", ".join(f"{kk} : {s:.3f}" for kk, s in scores.items())
        + f". Retenu : {k} groupes.",
        "- Accord avec la règle du déterminant (« le possible » contre l'adjectif) : "
        f"{agreement:.0%}. "
        "Au-delà de 90 %, les vecteurs ne feraient que refaire cette règle.",
        "",
    ]
    for c in order:
        idx = [i for i in range(len(items)) if labels[i] == c]
        spread = Counter(items[i]["work"] for i in idx)
        nominal = sum(items[i]["nominal"] for i in idx)
        dist = {i: float(np.linalg.norm(x[i] - km.cluster_centers_[c])) for i in idx}
        central = sorted(idx, key=dist.get)[:5]
        rest = [i for i in idx if i not in central]
        drawn = rng.sample(rest, min(3, len(rest)))
        lines += [
            f"## Groupe {name[c]} : {len(idx)} occurrences",
            "",
            f"MM {spread['MM']}, EC {spread['EC']}, PM {spread['PM']} ; "
            f"après un déterminant : {nominal}.",
            "",
            "Les plus proches du centre :",
            "",
            *[
                f"{n}. « {items[i]['shown']} » ({items[i]['passage_id']})"
                for n, i in enumerate(central, 1)
            ],
            "",
            "Tirées au hasard :",
            "",
            *[
                f"{n}. « {items[i]['shown']} » ({items[i]['passage_id']})"
                for n, i in enumerate(drawn, 6)
            ],
            "",
        ]
    lines += [
        "## À juger",
        "",
        "Pour chaque groupe : un nom de sens en quelques mots, ou « pas un sens ».",
        "Puis, pour chaque groupe nommé, combien des 8 contextes correspondent à ce nom.",
        "Réussite : au moins deux groupes nommés comme des sens différents, au moins 6 contextes",
        "sur 8 dans chacun, et un accord avec la règle du déterminant sous 90 %.",
        "",
    ]
    (OUT / "possible_review.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"k={k} agreement={agreement:.2f} load={load_s:.0f}s encode={encode_s:.0f}s")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Spike S10: kinship between words with fastText (exp-s10-lexical-kinship).

Two steps:

  build   reads the pretrained French vectors (cc.fr.300.vec.gz) once and keeps, at
          half precision, the corpus lemmas plus the most frequent general words,
          in data/processed/fasttext/kinship.npz (outside git).
  report  writes a Markdown report for the user to judge: the field of an image and
          its passages, words over-represented around a concept and their groups, each
          group read as a field, the length control on the light field, and entry
          points for query words absent from the corpus.

Field weights follow dec-weight-of-a-lexical-field-in-a-passage; the test follows
rule-how-to-read-the-field-over-representation-test.

Usage:
  uv run --group eval python -m eval.scripts.lexical_kinship build
  uv run --group eval python -m eval.scripts.lexical_kinship report
"""

from __future__ import annotations

import argparse
import gzip
import json
import math
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
from scipy.cluster.hierarchy import fcluster, linkage

ROOT = Path(__file__).resolve().parents[2]
LEMMAS = ROOT / "data/processed/lemmas"
CHUNKS = ROOT / "data/processed/chunks"
VECTORS = ROOT / "models_cache/fasttext/cc.fr.300.vec.gz"
STORE = ROOT / "data/processed/fasttext/kinship.npz"
RESULTS = ROOT / "eval/results"

CONTENT_POS = ("NOUN", "VERB", "ADJ")
MIN_LEN = 2  # single letters come from figures (points A, B, t)
MIN_COUNT = 3  # a lemma needs this many occurrences to be offered as a neighbour
NEIGHBOURS = 20  # dec-weight-of-a-lexical-field-in-a-passage: past 20, noise; the agent prunes
GENERAL_TOP = 200_000  # general words kept for query words absent from the corpus
SHOWN = 20  # the success criterion judges the first 20 items
PRIOR_SIZE = 1_000.0  # strength of the corpus-wide prior in the log-odds
Z_MIN = 3.0  # about 5,000 words are tested per concept
GROUPED = 60  # over-represented words grouped by kinship
GROUP_DISTANCE = 0.6  # cosine distance at which groups stop merging (not validated)
GROUPS_AS_FIELDS = 8  # strongest groups of two words or more read as fields
BM25_K1, BM25_B = 1.2, 0.75
DRAWS = 10_000  # permutations and bootstrap draws
SEED = 20261209

TEST_WORDS = ("possible", "virtuel")
ABSENT_WORDS = ("potentialité", "virtualisation", "chimériquement", "fluidifier")
CONTROL_CONCEPTS = (
    "possible", "virtuel", "durée", "mémoire", "intuition", "espace", "temps", "matière",
    "esprit", "liberté", "conscience", "vie", "instinct", "intelligence", "rire", "morale",
    "religion", "mouvement", "perception", "souvenir",
)  # fmt: skip


# --- corpus -----------------------------------------------------------------


@dataclass
class Passage:
    id: str
    work: str
    lemmas: list[str]
    surface: dict[str, str] = field(default_factory=dict)  # first surface form per lemma


def load_passages() -> list[Passage]:
    passages = []
    for path in sorted(LEMMAS.glob("*.json")):
        work = path.stem
        for chunk in json.loads(path.read_text()):
            lemmas, surface = [], {}
            for tok in chunk["tokens"]:
                lemma = tok["lemma"].lower()
                if tok["pos"] in CONTENT_POS and lemma.isalpha() and len(lemma) >= MIN_LEN:
                    lemmas.append(lemma)
                    surface.setdefault(lemma, tok["text"])
            passages.append(Passage(chunk["chunk_id"], work, lemmas, surface))
    return passages


def load_texts() -> dict[str, str]:
    texts = {}
    for path in sorted(CHUNKS.glob("*.json")):
        for chunk in json.loads(path.read_text()):
            texts[chunk["chunk_id"]] = chunk["text"]
    return texts


@dataclass
class Corpus:
    passages: list[Passage]
    counts: Counter  # occurrences per lemma
    df: Counter  # passages per lemma
    tf: list[Counter]  # occurrences per lemma, per passage
    lengths: np.ndarray  # content words per passage
    works: np.ndarray  # work of each passage

    @classmethod
    def load(cls) -> Corpus:
        passages = load_passages()
        tf = [Counter(p.lemmas) for p in passages]
        df = Counter(w for c in tf for w in c)
        counts = Counter()
        for c in tf:
            counts.update(c)
        lengths = np.array([len(p.lemmas) for p in passages], dtype=float)
        works = np.array([p.work for p in passages])
        return cls(passages, counts, df, tf, lengths, works)

    def idf(self, w: str) -> float:
        """Rarity used in field rates: log(N / passages containing w)."""
        return math.log(len(self.passages) / self.df[w]) if self.df[w] else 0.0

    def bm25_idf(self, w: str) -> float:
        n, d = len(self.passages), self.df[w]
        return math.log((n - d + 0.5) / (d + 0.5) + 1)


# --- vectors ----------------------------------------------------------------


def build(corpus: Corpus) -> None:
    lemmas = set(corpus.counts)
    words, rows, in_corpus = [], [], []
    seen: set[str] = set()
    with gzip.open(VECTORS, "rt", encoding="utf-8", errors="replace") as f:
        next(f)  # header: count and dimension
        for rank, line in enumerate(f):
            word, _, rest = line.partition(" ")
            general = rank < GENERAL_TOP and word.isalpha()
            if word in seen or not (word in lemmas or general):
                continue
            seen.add(word)
            vec = np.asarray(rest.split(), dtype=np.float32)
            vec /= np.linalg.norm(vec) or 1.0
            words.append(word)
            rows.append(vec.astype(np.float16))
            in_corpus.append(word in lemmas)
    STORE.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        STORE, words=np.array(words), vectors=np.stack(rows), in_corpus=np.array(in_corpus)
    )
    frequent = [w for w, c in corpus.counts.items() if c >= MIN_COUNT]
    print(f"{len(words)} vectors kept, {sum(in_corpus)} of {len(lemmas)} corpus lemmas")
    print(
        f"lemmas with >= {MIN_COUNT} occurrences: "
        f"{sum(w in seen for w in frequent)} of {len(frequent)} have a vector"
    )


@dataclass
class Kinship:
    words: list[str]
    vectors: np.ndarray  # float32, unit rows
    index: dict[str, int]
    candidates: np.ndarray  # row ids offered as neighbours: corpus lemmas with >= MIN_COUNT

    @classmethod
    def load(cls, counts: Counter) -> Kinship:
        data = np.load(STORE)
        words = data["words"].tolist()
        index = {w: i for i, w in enumerate(words)}
        cand = np.array([i for i, w in enumerate(words) if counts[w] >= MIN_COUNT])
        return cls(words, data["vectors"].astype(np.float32), index, cand)

    def vector(self, words: list[str]) -> np.ndarray | None:
        rows = [self.vectors[self.index[w]] for w in words if w in self.index]
        if not rows:
            return None
        v = np.mean(rows, axis=0)
        return v / np.linalg.norm(v)

    def neighbours(self, words: list[str], k: int = NEIGHBOURS) -> list[tuple[str, float]]:
        v = self.vector(words)
        if v is None:
            return []
        sims = self.vectors[self.candidates] @ v
        out = []
        for j in np.argsort(-sims):
            w = self.words[self.candidates[j]]
            if w not in words:
                out.append((w, float(sims[j])))
            if len(out) == k:
                break
        return out

    def field(self, seeds: list[str]) -> dict[str, float]:
        """Field built from seed words: their nearest lemmas with their similarity to the seed
        (the mean vector when there are several); seeds weigh 1."""
        return dict(self.neighbours(seeds)) | {w: 1.0 for w in seeds}


# --- field weights ------------------------------------------------------------


def field_hits(f: dict[str, float], corpus: Corpus, exclude: str | None = None) -> np.ndarray:
    """Weighted occurrences of a field per passage: sum of sim * idf * occurrences."""
    weights = {w: s * corpus.idf(w) for w, s in f.items() if w != exclude}
    return np.array(
        [sum(weights[w] * c for w, c in tf.items() if w in weights) for tf in corpus.tf]
    )


def bm25(f: dict[str, float], corpus: Corpus) -> np.ndarray:
    """BM25 with the field as the query, each word weighted by its similarity to the seed."""
    norm = BM25_K1 * (1 - BM25_B + BM25_B * corpus.lengths / corpus.lengths.mean())
    scores = np.zeros(len(corpus.passages))
    for w, s in f.items():
        tf = np.array([c[w] for c in corpus.tf], dtype=float)
        if tf.any():
            scores += s * corpus.bm25_idf(w) * tf * (BM25_K1 + 1) / (tf + norm)
    return scores


@dataclass
class Test:
    ratio: float
    low: float
    high: float
    p: float
    q: float = float("nan")  # p corrected by Benjamini-Hochberg


def over_representation(concept: str, f: dict[str, float], corpus: Corpus, rng) -> Test | None:
    """rule-how-to-read-the-field-over-representation-test.

    Ratio standardized by work: the field's weighted hits in passages with the concept, divided
    by the hits expected if those passages had the rate of the passages of the same work without
    it. A concept concentrated in a work where the field is common is not counted as a link.
    p by permutation of the labels inside each work, interval by bootstrap of passages inside
    each work and group. The concept itself is never counted.
    """
    has = np.array([concept in tf for tf in corpus.tf])
    # works where the concept occurs and where some passages lack it
    works = [w for w in sorted(set(corpus.works[has])) if (~has & (corpus.works == w)).any()]
    keep = np.isin(corpus.works, works)
    if (has & keep).sum() < 10:
        return None
    hits = field_hits(f, corpus, exclude=concept)[keep]
    sizes = (corpus.lengths - np.array([tf[concept] for tf in corpus.tf]))[keep]
    label, strata = has[keep], corpus.works[keep]
    columns = [np.flatnonzero(strata == w) for w in works]

    def ratios(lab: np.ndarray) -> np.ndarray:
        """Standardized ratio for each row of a matrix of labels (rows, passages)."""
        observed = np.zeros(len(lab))
        expected = np.zeros(len(lab))
        for idx in columns:
            g = lab[:, idx]
            h, n = hits[idx], sizes[idx]
            ha, na = g @ h, g @ n
            hb, nb = (~g) @ h, (~g) @ n
            observed += ha
            expected += na * hb / nb
        return observed / expected

    observed = float(ratios(label[None, :])[0])
    perms = np.empty((DRAWS, len(label)), dtype=bool)
    for idx in columns:
        order = np.argsort(rng.random((DRAWS, len(idx))), axis=1)
        perms[:, idx] = label[idx][order]
    p = (1 + np.sum(ratios(perms) >= observed)) / (1 + DRAWS)

    boot = np.empty((DRAWS, len(label)), dtype=int)
    for idx in columns:
        for v in (True, False):
            cell = idx[label[idx] == v]
            pos = np.flatnonzero(label[idx] == v)
            boot[:, idx[pos]] = cell[rng.integers(0, len(cell), (DRAWS, len(cell)))]
    # a resampled passage keeps its label and its work: draws stay inside each cell
    low, high = np.percentile(boot_ratios(boot, hits, sizes, label, columns), [2.5, 97.5])
    return Test(observed, float(low), float(high), float(p))


def boot_ratios(boot, hits, sizes, label, columns) -> np.ndarray:
    """Standardized ratio for each bootstrap draw (each row holds resampled passage indices)."""
    observed = np.zeros(len(boot))
    expected = np.zeros(len(boot))
    for idx in columns:
        picked = boot[:, idx]
        lab = label[idx]
        h, n = hits[picked], sizes[picked]
        ha, na = h[:, lab].sum(1), n[:, lab].sum(1)
        hb, nb = h[:, ~lab].sum(1), n[:, ~lab].sum(1)
        observed += ha
        expected += na * hb / nb
    return observed / expected


def benjamini_hochberg(tests: list[Test]) -> None:
    order = sorted(range(len(tests)), key=lambda i: tests[i].p)
    m, running = len(tests), 1.0
    for rank in range(m, 0, -1):
        i = order[rank - 1]
        running = min(running, tests[i].p * m / rank)
        tests[i].q = running


def fmt(t: Test) -> str:
    return f"{t.ratio:.2f} [{t.low:.2f}, {t.high:.2f}], q = {t.q:.4f}"


def rate_by_work(hits: np.ndarray, corpus: Corpus) -> list[tuple[float, str]]:
    """Weighted rate of a field in each work, against the corpus average (1.00)."""
    overall = hits.sum() / corpus.lengths.sum()
    out = []
    for work in sorted(set(corpus.works)):
        m = corpus.works == work
        out.append((hits[m].sum() / corpus.lengths[m].sum() / overall, work))
    return out


# --- image: from words to their field, then to passages ----------------------


def image_section(words: list[str], kin: Kinship, corpus: Corpus, texts) -> list[str]:
    f = kin.field(words)
    near = kin.neighbours(words)
    out = [f"### From an image: {', '.join(words)}", ""]
    out.append(
        f"The {SHOWN} nearest corpus lemmas (of {NEIGHBOURS} kept), with similarity, corpus count "
        "and weight in the field (similarity x idf):"
    )
    out.append("")
    out += [
        f"{i}. {w} ({s:.2f}, {corpus.counts[w]}, {s * corpus.idf(w):.2f})"
        for i, (w, s) in enumerate(near[:SHOWN], 1)
    ]
    out += ["", "Weighted rate of the field per work, against the corpus average (1.00):", ""]
    out += [f"- {work}: {r:.2f}" for r, work in rate_by_work(field_hits(f, corpus), corpus)]
    scores = bm25(f, corpus)
    order = sorted(range(len(scores)), key=lambda i: (-scores[i], corpus.passages[i].id))
    out += ["", f"The {SHOWN} passages ranked first by BM25 over the field:", ""]
    for rank, i in enumerate(order[:SHOWN], 1):
        p = corpus.passages[i]
        found = sorted({w for w in p.lemmas if w in f}, key=lambda w: -f[w] * corpus.idf(w))
        out.append(f"{rank}. `{p.id}` ({scores[i]:.1f}): {', '.join(found[:8])}")
        out.append(f"   > {excerpt(texts.get(p.id, ''), p.surface[found[0]])}")
    return out + [""]


def excerpt(text: str, surface: str, width: int = 90) -> str:
    at = text.find(surface)
    if at < 0:
        return text[: 2 * width].replace("\n", " ") + "…"
    start, end = max(0, at - width), min(len(text), at + len(surface) + width)
    head, tail = ("…" if start else ""), ("…" if end < len(text) else "")
    return head + text[start:end].replace("\n", " ") + tail


# --- concept: over-represented words, their groups, each group as a field ------


def log_odds(concept: str, corpus: Corpus) -> tuple[dict[str, float], Counter]:
    """z-scores of the log-odds ratio with an informative Dirichlet prior (Monroe et al. 2008):
    words in passages with the concept against passages of the same works without it.

    Rates are per word, not per passage, so long passages do not count more than their length.
    """
    works = {p.work for p in corpus.passages if concept in p.lemmas}
    with_c, without = Counter(), Counter()
    for p, tf in zip(corpus.passages, corpus.tf, strict=True):
        if p.work in works:
            target = with_c if concept in tf else without
            target.update({w: c for w, c in tf.items() if w != concept})
    n_a, n_b = sum(with_c.values()), sum(without.values())
    total = sum(corpus.counts.values())
    z = {}
    for w in set(with_c) | set(without):
        a = PRIOR_SIZE * corpus.counts[w] / total
        ya, yb = with_c[w], without[w]
        la = math.log((ya + a) / (n_a + PRIOR_SIZE - ya - a))
        lb = math.log((yb + a) / (n_b + PRIOR_SIZE - yb - a))
        z[w] = (la - lb) / math.sqrt(1 / (ya + a) + 1 / (yb + a))
    return z, with_c


def group_by_kinship(words: list[str], weight: dict[str, float], kin: Kinship) -> list[list[str]]:
    """Hierarchical clustering on fastText vectors, strongest group first."""
    if len(words) < 2:
        return [[w] for w in words]
    vecs = np.stack([kin.vectors[kin.index[w]] for w in words])
    tree = linkage(vecs, method="average", metric="cosine")
    labels = fcluster(tree, t=GROUP_DISTANCE, criterion="distance")
    by_group = defaultdict(list)
    for w, g in zip(words, labels, strict=True):
        by_group[g].append(w)
    return sorted(by_group.values(), key=lambda ws: -sum(weight[w] for w in ws))


def concept_section(concept: str, kin: Kinship, corpus: Corpus, rng) -> list[str]:
    z, with_c = log_odds(concept, corpus)
    top = [
        w
        for w, s in sorted(z.items(), key=lambda t: -t[1])
        if s >= Z_MIN and corpus.counts[w] >= MIN_COUNT
    ]
    groups = group_by_kinship([w for w in top[:GROUPED] if w in kin.index], z, kin)
    n_with = sum(1 for tf in corpus.tf if concept in tf)
    out = [f"### From a concept: {concept}", ""]
    out.append(
        f"{n_with} passages contain it; {len(top)} words have z >= {Z_MIN:g} against passages "
        "of the same works without it."
    )
    out += ["", f"The {SHOWN} most over-represented words (z, occurrences with the concept):", ""]
    out += [f"{i}. {w} ({z[w]:.1f}, {with_c[w]})" for i, w in enumerate(top[:SHOWN], 1)]
    out += [
        "",
        f"The first {GROUPED} grouped by kinship (average linkage, cosine distance < "
        f"{GROUP_DISTANCE}), strongest first:",
        "",
    ]
    out += [f"- {', '.join(ws)}" for ws in groups]
    missing = [w for w in top[:GROUPED] if w not in kin.index]
    if missing:
        out += ["", f"Without a vector: {', '.join(missing)}"]
    out += groups_as_fields(groups, kin, corpus, rng)
    return out + [""]


def groups_as_fields(groups, kin: Kinship, corpus: Corpus, rng) -> list[str]:
    """Each group of two words or more, with its mean vector as seed, read as a field: where it
    is strongest, and whether it goes with each test word."""
    chosen = [g for g in groups if len(g) >= 2][:GROUPS_AS_FIELDS]
    if not chosen:
        return []
    out = [
        "",
        f"#### The {len(chosen)} strongest groups of two words or more, read as fields",
        "",
        f"Seed: the group's mean vector; field: the group and its {NEIGHBOURS} nearest lemmas. "
        "Strongest works: weighted rate against the corpus average. Around each test word: "
        "ratio [95% interval], q = permutation p-value corrected over the groups.",
        "",
        "| Group | Strongest works | " + " | ".join(f"around {w}" for w in TEST_WORDS) + " |",
        "|---|---|" + "---|" * len(TEST_WORDS),
    ]
    tests = {w: [] for w in TEST_WORDS}
    best = []
    for g in chosen:
        f = kin.field(g)
        by_work = sorted(rate_by_work(field_hits(f, corpus), corpus), reverse=True)
        best.append(", ".join(f"{w} {r:.2f}" for r, w in by_work[:2]))
        for w in TEST_WORDS:
            tests[w].append(over_representation(w, f, corpus, rng))
    for w in TEST_WORDS:
        benjamini_hochberg([t for t in tests[w] if t])
    for i, g in enumerate(chosen):
        cells = [fmt(tests[w][i]) if tests[w][i] else "n/a" for w in TEST_WORDS]
        out.append(f"| {', '.join(g)} | {best[i]} | " + " | ".join(cells) + " |")
    return out


# --- length control on the light field ---------------------------------------


def control_section(kin: Kinship, corpus: Corpus, rng) -> list[str]:
    f = kin.field(["lumière"])
    out = ["## Length control: the light field around every concept", ""]
    out.append(
        f"Light field: lumière and its {NEIGHBOURS} neighbours. For each concept, passages with it "
        "against passages of the same works without it; the concept itself is never counted. "
        "Per passage: share of passages holding a field word (the first try, biased by length). "
        "Weighted: rate of sim x idf per content word, ratio [95% interval], q = permutation "
        "p-value corrected over the concepts (rule-how-to-read-the-field-over-representation-test)."
    )
    out += [
        "",
        "| Concept | mean length with / without | per passage, with / without | weighted |",
        "|---|---|---|---|",
    ]
    rows = []
    for concept in CONTROL_CONCEPTS:
        t = over_representation(concept, f, corpus, rng)
        if t is None:
            continue
        has = np.array([concept in tf for tf in corpus.tf])
        others = np.isin(corpus.works, sorted(set(corpus.works[has]))) & ~has
        holds = np.array([any(w in f and w != concept for w in tf) for tf in corpus.tf])
        lengths = (corpus.lengths[has].mean(), corpus.lengths[others].mean())
        rows.append((concept, lengths, holds[has].mean(), holds[others].mean(), t))
    benjamini_hochberg([r[-1] for r in rows])
    for concept, (la, lb), sa, sb, t in rows:
        out.append(f"| {concept} | {la:.0f} / {lb:.0f} | {sa:.2f} / {sb:.2f} | {fmt(t)} |")
    n_passage = sum(sa > sb for _, _, sa, sb, _ in rows)
    n_weighted = sum(t.q < 0.05 and t.ratio > 1 for *_, t in rows)
    out += [
        "",
        f"Out of {len(rows)} concepts, the field looks more frequent per passage around "
        f"{n_passage}; weighted, it is significantly over-represented (q < 0.05) around "
        f"{n_weighted}.",
        "",
    ]
    return out


# --- query words absent from the corpus ---------------------------------------


def absent_section(kin: Kinship, corpus: Corpus) -> list[str]:
    out = ["## Query words absent from the corpus", ""]
    out.append(
        "A question may use a word Bergson never wrote. Its general fastText vector gives the "
        "nearest corpus lemmas; the agent removes off-topic ones, the rest enter with a low weight "
        "(dec-ppr-propagation)."
    )
    out.append("")
    for w in ABSENT_WORDS:
        if corpus.counts[w]:
            out.append(f"- {w}: present in the corpus ({corpus.counts[w]}), skipped.")
        elif w not in kin.index:
            out.append(f"- {w}: no vector among the {GENERAL_TOP:,} general words kept.")
        else:
            near = ", ".join(f"{n} ({s:.2f})" for n, s in kin.neighbours([w], k=10))
            out.append(f"- {w}: {near}")
    return out + [""]


def report(corpus: Corpus) -> Path:
    kin = Kinship.load(corpus.counts)
    texts = load_texts()
    rng = np.random.default_rng(SEED)
    lines = [
        "# Spike S10: kinship between words with fastText",
        "",
        f"Generated {datetime.now(UTC):%Y-%m-%d %H:%M} UTC. {len(corpus.passages)} passages, "
        f"{len(kin.candidates)} lemmas offered as neighbours "
        f"(>= {MIN_COUNT} occurrences, with a vector). Seed {SEED}, {DRAWS:,} draws.",
        "",
        "Success (agreed 2026-12-09): for each word and each use, at least 12 of the first "
        f"{SHOWN} items judged relevant by the user; the light field is no longer "
        "over-represented around every concept.",
        "",
        "## Test words",
        "",
    ]
    for w in TEST_WORDS:
        lines += image_section([w], kin, corpus, texts)
        lines += concept_section(w, kin, corpus, rng)
    lines += control_section(kin, corpus, rng)
    lines += absent_section(kin, corpus)
    RESULTS.mkdir(parents=True, exist_ok=True)
    path = RESULTS / f"s10_lexical_kinship_{datetime.now(UTC):%Y%m%dT%H%M%SZ}.md"
    path.write_text("\n".join(lines))
    return path


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("step", choices=("build", "report"))
    args = parser.parse_args()
    corpus = Corpus.load()
    if args.step == "build":
        build(corpus)
    else:
        print(report(corpus))


if __name__ == "__main__":
    main()

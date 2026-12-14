#!/usr/bin/env python3
"""Spike S1: LadybugDB against Qdrant on the same passages, vectors and questions.

Reads the passages and dense vectors from Qdrant (read-only), builds a
throwaway LadybugDB file from them, and compares word search, vector search
with and without a work filter, hybrid fusion, rebuild time and repeatability.

Usage: uv run --group eval --with ladybug==0.23.1 python -m eval.scripts.compare_stores
Requires Qdrant running with the built index, and network access the first
time, to download the LadybugDB extensions.
"""

from __future__ import annotations

import argparse
import json
import os
import tempfile
import time
from collections.abc import Callable
from pathlib import Path

import ladybug as lb
import numpy as np
from qdrant_client import QdrantClient, models

from eval.scripts.question_set import load_questions
from eval.scripts.run_replay import FASTEMBED_CACHE, METRICS, score_rankings
from eval.scripts.stats import compare_paired
from src.indexing.normalize import query_bm25_text, stem
from src.indexing.qdrant_index import COLLECTION_NAME, DENSE_VECTOR_NAME, SPARSE_VECTOR_NAME
from src.retrieval.hybrid import DEFAULT_PREFETCH_LIMIT, RRF_K, hybrid_search
from src.works import WORKS

DEPTH = 10
DIM = 1024
# Read every match, then sort with a tie-break: TOP and LIMIT alone cut ties arbitrarily.
FTS = "CALL QUERY_FTS_INDEX('Passage', '{index}', $q) WITH node, score {where} "
FTS += "RETURN node.id, score ORDER BY score DESC, node.id LIMIT $k"


class Ladybug:
    def __init__(self, path: Path, extensions: Path) -> None:
        self.conn = lb.Connection(lb.Database(str(path)))
        self.rows(f"CALL home_directory='{extensions}'")
        for extension in ("fts", "vector"):
            self.rows(f"INSTALL {extension}")
            self.rows(f"LOAD {extension}")

    def rows(self, query: str, **params) -> list[list]:
        result = self.conn.execute(query, params)
        rows = []
        while result.has_next():
            rows.append(result.get_next())
        return rows

    def build(self, passages: list[dict]) -> dict[str, float]:
        """Load the passages and create the indexes; seconds per step."""
        seconds = {}

        def step(name: str, action: Callable[[], object]) -> None:
            start = time.perf_counter()
            action()
            seconds[name] = time.perf_counter() - start

        self.rows(
            "CREATE NODE TABLE Passage(id STRING PRIMARY KEY, work STRING, text STRING, "
            f"stems STRING, vec FLOAT[{DIM}])"
        )
        # Empty, like the engine's: the default list is English.
        self.rows("CREATE NODE TABLE Stopword(word STRING PRIMARY KEY)")

        def load() -> None:
            self.rows("BEGIN TRANSACTION")
            for p in passages:
                self.rows(
                    "CREATE (:Passage {id: $id, work: $work, text: $text, stems: $stems, "
                    f"vec: CAST($vec, 'FLOAT[{DIM}]')}})",
                    **p,
                )
            self.rows("COMMIT")

        step("load", load)
        # Their tokenizer and stemmer, on the raw text.
        step(
            "fts native",
            lambda: self.rows(
                "CALL CREATE_FTS_INDEX('Passage', 'native', ['text'], "
                "stemmer := 'french', stopwords := 'Stopword')"
            ),
        )
        # Our stems, their index.
        step(
            "fts stems",
            lambda: self.rows(
                "CALL CREATE_FTS_INDEX('Passage', 'stems', ['stems'], "
                "stemmer := 'none', stopwords := 'Stopword')"
            ),
        )
        step("hnsw", lambda: self.rows("CALL CREATE_VECTOR_INDEX('Passage', 'hnsw', 'vec')"))
        for work in WORKS:
            self.rows(
                f"CALL PROJECT_GRAPH('only_{work}', {{'Passage': 'n.work = \"{work}\"'}}, [])"
            )
        return seconds

    def words(self, index: str, text: str, k: int, work: str | None = None) -> list[str]:
        where = "WHERE node.work = $w" if work else ""
        params = {"w": work} if work else {}
        query = FTS.format(index=index, where=where)
        return [row[0] for row in self.rows(query, q=text, k=k, **params)]

    def exact(self, vector: list[float], k: int, work: str | None = None) -> list[str]:
        """Compare with every vector: no index, no approximation."""
        where, params = ("WHERE p.work = $w", {"w": work}) if work else ("", {})
        return [
            row[0]
            for row in self.rows(
                f"MATCH (p:Passage) {where} RETURN p.id, "
                f"array_cosine_similarity(p.vec, CAST($v, 'FLOAT[{DIM}]')) AS s "
                "ORDER BY s DESC, p.id LIMIT $k",
                v=vector,
                k=k,
                **params,
            )
        ]

    def hnsw(self, vector: list[float], k: int, work: str | None = None) -> list[str]:
        target = f"only_{work}" if work else "Passage"
        return [
            row[0]
            for row in self.rows(
                f"CALL QUERY_VECTOR_INDEX('{target}', 'hnsw', $v, $k) "
                "RETURN node.id, distance ORDER BY distance, node.id",
                v=vector,
                k=k,
            )
        ]


def fuse(rankings: list[list[str]], k: int = RRF_K) -> list[str]:
    """Reciprocal rank fusion as Qdrant computes it (ranks from 0)."""
    scores: dict[str, float] = {}
    for ranking in rankings:
        for rank, chunk_id in enumerate(ranking):
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1 / (k + rank)
    # Rounded so that float noise does not decide ties.
    return sorted(scores, key=lambda c: (-round(scores[c], 6), c))


def overlap(found: list[str], truth: list[str]) -> float:
    return len(set(found) & set(truth)) / len(truth)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--qdrant-url", default="http://localhost:6333")
    parser.add_argument("--output", type=Path, help="Also write the results as JSON.")
    parser.add_argument("--workdir", type=Path, default=Path(tempfile.gettempdir()) / "s1-store")
    args = parser.parse_args()
    args.workdir.mkdir(parents=True, exist_ok=True)

    os.environ.setdefault("FASTEMBED_CACHE_PATH", str(FASTEMBED_CACHE))
    from src.indexing.embeddings import DenseEmbedder, SparseEmbedder

    client = QdrantClient(url=args.qdrant_url)
    points, _ = client.scroll(
        COLLECTION_NAME, limit=10_000, with_payload=True, with_vectors=[DENSE_VECTOR_NAME]
    )
    points.sort(key=lambda p: p.payload["chunk_id"])
    passages = [
        {
            "id": p.payload["chunk_id"],
            "work": p.payload["work_id"],
            "text": p.payload["text"],
            "stems": " ".join(t.stem for t in stem(p.payload["text"])),
            "vec": p.vector[DENSE_VECTOR_NAME],
        }
        for p in points
    ]
    ids = np.array([p["id"] for p in passages])
    works = np.array([p["work"] for p in passages])
    matrix = np.array([p["vec"] for p in passages], dtype=np.float64)
    matrix /= np.linalg.norm(matrix, axis=1, keepdims=True)

    items = [item for item in load_questions() if item.answerable]
    dense, sparse = DenseEmbedder(), SparseEmbedder()
    vectors = {item.id: dense.embed([item.query])[0] for item in items}
    stems = {item.id: query_bm25_text(item.query) for item in items}
    sparse_queries = {i: sparse.embed_query([text])[0] for i, text in stems.items()}

    def truth(vector: list[float], k: int, work: str | None = None) -> list[str]:
        scores = matrix @ (np.array(vector) / np.linalg.norm(vector))
        if work:
            scores = np.where(works == work, scores, -np.inf)
        return ids[np.lexsort((ids, -scores))[:k]].tolist()

    def qdrant(using: str, query, k: int, work: str | None = None) -> list[str]:
        only = None
        if work:
            match = models.MatchValue(value=work)
            only = models.Filter(must=[models.FieldCondition(key="work_id", match=match)])
        response = client.query_points(
            COLLECTION_NAME,
            query=query,
            using=using,
            limit=k,
            query_filter=only,
            with_payload=["chunk_id"],
        )
        return [p.payload["chunk_id"] for p in response.points]

    def qdrant_words(i: str, k: int) -> list[str]:
        indices, values = sparse_queries[i]
        return qdrant(SPARSE_VECTOR_NAME, models.SparseVector(indices=indices, values=values), k)

    report: dict = {"passages": len(passages), "questions": len(items)}
    builds = []
    stores = []
    for n in (1, 2):
        path = args.workdir / f"build{n}.lbdb"
        for old in args.workdir.glob(f"build{n}.lbdb*"):
            old.unlink()
        store = Ladybug(path, args.workdir)
        builds.append({k: round(v, 2) for k, v in store.build(passages).items()})
        store.rows("CHECKPOINT")
        builds[-1]["file MB"] = round(path.stat().st_size / 1e6, 1)
        stores.append(store)
    report["builds"] = builds
    store = stores[0]

    # Words only: LadybugDB reads a `?` in the query as a wildcard for any character.
    texts = {item.id: " ".join(t.text for t in stem(item.query)) for item in items}
    n50 = DEFAULT_PREFETCH_LIMIT

    def configs(s: Ladybug) -> dict[str, Callable[[str], list[str]]]:
        return {
            "qdrant words": lambda i: qdrant_words(i, DEPTH),
            "ladybug words native": lambda i: s.words("native", texts[i], DEPTH),
            "ladybug words stems": lambda i: s.words("stems", stems[i], DEPTH),
            "qdrant vectors": lambda i: qdrant(DENSE_VECTOR_NAME, vectors[i], DEPTH),
            "ladybug vectors exact": lambda i: s.exact(vectors[i], DEPTH),
            "ladybug vectors hnsw": lambda i: s.hnsw(vectors[i], DEPTH),
            "qdrant hybrid": lambda i: fuse(
                [qdrant(DENSE_VECTOR_NAME, vectors[i], n50), qdrant_words(i, n50)]
            )[:DEPTH],
            "ladybug hybrid native": lambda i: fuse(
                [s.exact(vectors[i], n50), s.words("native", texts[i], n50)]
            )[:DEPTH],
            "ladybug hybrid stems": lambda i: fuse(
                [s.exact(vectors[i], n50), s.words("stems", stems[i], n50)]
            )[:DEPTH],
        }

    rankings: dict[str, dict[str, list[str]]] = {}
    latency = {}
    for name, search in configs(store).items():
        rankings[name], times = {}, []
        for item in items:
            start = time.perf_counter()
            rankings[name][item.id] = search(item.id)
            times.append((time.perf_counter() - start) * 1000)
        latency[name] = [round(float(np.percentile(times, q)), 1) for q in (50, 95)]
    report["latency ms p50 p95"] = latency

    engine = {
        item.id: [c.chunk_id for c in hybrid_search(client, item.query, dense, sparse, DEPTH)]
        for item in items
    }
    report["fusion equals the engine"] = sum(
        engine[i] == rankings["qdrant hybrid"][i] for i in engine
    )

    scores = score_rankings(items, rankings)
    report["scores"] = {
        name: {metric: round(float(np.mean(scores[name][metric])), 3) for metric in METRICS}
        for name in rankings
    }
    report["paired"] = {}
    for before, after in (
        ("qdrant words", "ladybug words native"),
        ("qdrant words", "ladybug words stems"),
        ("qdrant hybrid", "ladybug hybrid native"),
        ("qdrant hybrid", "ladybug hybrid stems"),
    ):
        for metric in ("recall@10", "nDCG@10"):
            c = compare_paired(scores[before][metric], scores[after][metric])
            report["paired"][f"{before} -> {after}, {metric}"] = (
                f"{c.diff.mean:+.3f} [{c.diff.low:+.3f}, {c.diff.high:+.3f}] "
                f"p={c.p_value:.3f} {c.wins}/{c.ties}/{c.losses}"
            )

    # Share of the true nearest passages returned: over the corpus, then inside each work.
    channels = {
        "qdrant": lambda v, w: qdrant(DENSE_VECTOR_NAME, v, DEPTH, w),
        "ladybug exact": lambda v, w: store.exact(v, DEPTH, w),
        "ladybug hnsw": lambda v, w: store.hnsw(v, DEPTH, w),
    }
    report["vector recall against exact"] = {}
    for name, search in channels.items():
        free = [overlap(search(v, None), truth(v, DEPTH)) for v in vectors.values()]
        kept = [overlap(search(v, w), truth(v, DEPTH, w)) for v in vectors.values() for w in WORKS]
        report["vector recall against exact"][name] = {
            "no filter": round(float(np.mean(free)), 4),
            "by work": round(float(np.mean(kept)), 4),
            "worst by work": round(min(kept), 2),
        }

    # Word search under a filter must be the unfiltered ranking restricted to the work.
    by_id = {p["id"]: p["work"] for p in passages}
    report["word filter exact"] = all(
        store.words("stems", stems[i], DEPTH, w)
        == [c for c in store.words("stems", stems[i], len(passages)) if by_id[c] == w][:DEPTH]
        for i in stems
        for w in WORKS
    )

    changed = {}
    for label, other in (("same file", store), ("second build", stores[1])):
        for name, search in configs(other).items():
            if name.startswith("ladybug"):
                changed[f"{name}, {label}"] = sum(
                    search(item.id) != rankings[name][item.id] for item in items
                )
    report["questions whose ranking changed"] = changed

    text = json.dumps(report, indent=2, ensure_ascii=False)
    print(text)
    if args.output:
        args.output.write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

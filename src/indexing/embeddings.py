"""Dense and sparse embedding generation for the Qdrant hybrid index.

- Dense: BGE-M3 (`BAAI/bge-m3`), raw chunk text only — no title/section
  prefixing. Contextual enrichment was considered and deliberately
  deferred to the generation step (docs/legacy/ROADMAP.md, Sprint 5).
- Sparse: BM25 via FastEmbed's built-in `Qdrant/bm25` sparse embedder,
  rather than hand-rolled document-frequency/BM25-weighting code — a
  solved problem. FastEmbed's own stemming step is disabled: the caller
  (src/indexing/indexer.py) is expected to pass text already normalized
  by `src.indexing.normalize.normalize_text(...).bm25_text`, computed
  once per chunk rather than here, so stemming doesn't run twice for
  chunks whose stems are also persisted to disk.
"""

from __future__ import annotations

import tomllib
from functools import cached_property
from pathlib import Path

import numpy as np
import torch
from fastembed.sparse.bm25 import Bm25
from huggingface_hub import hf_hub_download
from sentence_transformers import SentenceTransformer

DENSE_MODEL = "BAAI/bge-m3"
DENSE_DIM = 1024
TOKEN_BATCH = 16
TOKEN_LIMIT = 512  # tokens of a context; 120 words take about 200
SPARSE_MODEL = "Qdrant/bm25"
SPARSE_LANGUAGE = "french"

_PYPROJECT = Path(__file__).resolve().parent.parent.parent / "pyproject.toml"


def _pinned_bge_m3_revision() -> str:
    config = tomllib.loads(_PYPROJECT.read_text(encoding="utf-8"))
    return config["tool"]["bergson"]["model-versions"]["bge_m3_revision"]


class DenseEmbedder:
    def __init__(self) -> None:
        self._model = SentenceTransformer(DENSE_MODEL, revision=_pinned_bge_m3_revision())

    def embed(self, texts: list[str]) -> list[list[float]]:
        return self._model.encode(texts, show_progress_bar=False).tolist()

    @cached_property
    def _colbert(self) -> torch.nn.Linear:
        """The token head of BGE-M3, which sentence-transformers does not load (4 MB)."""
        path = hf_hub_download(DENSE_MODEL, "colbert_linear.pt", revision=_pinned_bge_m3_revision())
        state = torch.load(path, map_location="cpu", weights_only=True)
        head = torch.nn.Linear(state["weight"].shape[1], state["weight"].shape[0])
        head.load_state_dict(state)
        return head.to(self._model.device, next(self._model.parameters()).dtype).eval()

    @torch.inference_mode()
    def token_vectors(self, contexts: list[tuple[str, int, int]]) -> np.ndarray:
        """One unit vector per (text, start, end): the characters from start to end as the model
        reads them in that text, the mean of their ColBERT token vectors. Same model as `embed`."""
        tokenizer, network = self._model[0].tokenizer, self._model[0].auto_model
        device = self._model.device
        out: list[np.ndarray | None] = [None] * len(contexts)
        by_length = sorted(range(len(contexts)), key=lambda i: len(contexts[i][0]))
        for b in range(0, len(by_length), TOKEN_BATCH):
            batch = by_length[b : b + TOKEN_BATCH]
            encoded = tokenizer(
                [contexts[i][0] for i in batch],
                return_offsets_mapping=True,
                padding=True,
                truncation=True,
                max_length=TOKEN_LIMIT,
                return_tensors="pt",
            )
            offsets = encoded.pop("offset_mapping").tolist()
            inputs = {name: tensor.to(device) for name, tensor in encoded.items()}
            tokens = self._colbert(network(**inputs).last_hidden_state)
            for row, i in enumerate(batch):
                _, start, end = contexts[i]
                inside = [
                    t for t, (s, e) in enumerate(offsets[row]) if s < min(e, end) and e > start
                ]
                if not inside:
                    raise ValueError(f"no token of the model at {start}-{end} of context {i}")
                vector = torch.nn.functional.normalize(tokens[row, inside].mean(0), dim=0)
                out[i] = vector.float().cpu().numpy()
        if device.type == "mps":
            torch.mps.empty_cache()  # its buffers would otherwise stay beside the reranker
        return np.stack(out)


class SparseEmbedder:
    def __init__(self) -> None:
        self._model = Bm25(
            model_name=SPARSE_MODEL,
            language=SPARSE_LANGUAGE,
            disable_stemmer=True,
        )

    def embed(self, bm25_texts: list[str]) -> list[tuple[list[int], list[float]]]:
        """Document-side embedding: term frequency with length-saturation
        weighting (`k`/`b`/`avg_len`). Use only for chunks being indexed —
        `embed_query` is the counterpart for queries. `bm25_texts` must
        already be normalized (e.g. `Normalization.bm25_text`) — this
        does not stem or lemmatize."""
        return [(e.indices.tolist(), e.values.tolist()) for e in self._model.embed(bm25_texts)]

    def embed_query(self, bm25_texts: list[str]) -> list[tuple[list[int], list[float]]]:
        """Query-side embedding: flat presence weight (1.0) per term, no
        TF-saturation or document-length normalization — in BM25, term
        frequency weighting belongs to the document side only; the query
        side just signals which terms are present (fastembed's
        `Bm25.query_embed`, as opposed to `Bm25.embed` used for
        indexing). `bm25_texts` must already be normalized."""
        return [
            (e.indices.tolist(), e.values.tolist()) for e in self._model.query_embed(bm25_texts)
        ]

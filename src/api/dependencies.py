"""Process-wide singletons of the search: the Qdrant client and the three models (dense embedder,
sparse embedder, cross-encoder reranker). Each is expensive to construct and safe to reuse across
requests: `lru_cache` gives one per process, built on first use rather than at import.
"""

from __future__ import annotations

import os
from functools import lru_cache

from qdrant_client import QdrantClient

from src.indexing.embeddings import DenseEmbedder, SparseEmbedder
from src.indexing.qdrant_index import COLLECTION_NAME
from src.retrieval.reranking import CrossEncoderReranker

# The index of a development setup by default; bergson.py gives that of an installation
QDRANT_URL = os.environ.get("QDRANT_URL", "http://localhost:6333")


@lru_cache(maxsize=1)
def get_qdrant_client() -> QdrantClient:
    return QdrantClient(url=QDRANT_URL)


@lru_cache(maxsize=1)
def get_dense_embedder() -> DenseEmbedder:
    return DenseEmbedder()


@lru_cache(maxsize=1)
def get_sparse_embedder() -> SparseEmbedder:
    return SparseEmbedder()


@lru_cache(maxsize=1)
def get_reranker() -> CrossEncoderReranker:
    return CrossEncoderReranker()


__all__ = [
    "COLLECTION_NAME",
    "get_dense_embedder",
    "get_qdrant_client",
    "get_reranker",
    "get_sparse_embedder",
]

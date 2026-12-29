"""Second half of `uv run bergson.py installer`, run with the libraries of the installation: the
archive of the texts, Qdrant, the models, then a real search that says how fast this computer is.

Run by bergson.py, which tells it by the environment where the models go.
Each step is skipped when its result is already there, so the installation can be started again.
BERGSON_ARCHIVE names an archive on the disk to use in place of the published one.
"""

from __future__ import annotations

import asyncio
import hashlib
import os
import platform
import shutil
import statistics
import sys
import tarfile
import tomllib
import zipfile
from pathlib import Path

import httpx

import bergson
from bergson import HOME, QDRANT, READY, ROOT, TEXTS, say
from src.indexing.qdrant_index import COLLECTION_NAME

PINNED = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["bergson"]
# What the search reads of each repository: BGE-M3 also holds a copy of 2.3 GB in another format.
MODELS = {
    "BAAI/bge-m3": (
        "bge_m3_revision",
        ["*.json", "1_Pooling/*", "sentencepiece.bpe.model", "pytorch_model.bin"]
        + ["colbert_linear.pt"],
    ),
    "BAAI/bge-reranker-v2-m3": (
        "bge_reranker_v2_m3_revision",
        ["*.json", "sentencepiece.bpe.model", "model.safetensors"],
    ),
}
# Real questions, of unequal length, to measure a usual search
TRIALS = [
    "la durée vécue et le temps mesuré par les horloges",
    "Quelle thèse Bergson explique-t-il à travers l'image du morceau de sucre qui fond ?",
    "le comique naît du mécanique plaqué sur du vivant",
]


def digest(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def fetch(url: str, sha256: str, to: Path) -> None:
    """Downloads a file and refuses it if it is not the one expected."""
    part = to.with_name(to.name + ".part")
    to.parent.mkdir(parents=True, exist_ok=True)
    with httpx.stream("GET", url, follow_redirects=True, timeout=60) as answer:
        answer.raise_for_status()
        total, done, shown = int(answer.headers.get("content-length", 0)), 0, 0
        with part.open("wb") as file:
            for piece in answer.iter_bytes(1 << 20):
                file.write(piece)
                done += len(piece)
                if total and done * 10 // total > shown:
                    shown = done * 10 // total
                    say(f"     {shown * 10} %")
    check(part, sha256)
    part.replace(to)


def check(path: Path, sha256: str) -> None:
    if digest(path) != sha256:
        if path.suffix == ".part":
            path.unlink()
        raise RuntimeError(f"Le fichier {path.name} n'est pas celui attendu : il est refusé.")


def texts() -> None:
    """The archive, opened beside and put in place whole: never half of it."""
    wanted = PINNED["archive"]
    mark = TEXTS / "empreinte"
    if mark.exists() and mark.read_text(encoding="utf-8") == wanted["sha256"]:
        return
    if given := os.environ.get("BERGSON_ARCHIVE"):
        archive = Path(given)
        check(archive, wanted["sha256"])
    else:
        archive = HOME / "textes.tar.gz"
        fetch(wanted["url"], wanted["sha256"], archive)
    beside = HOME / "textes.nouveau"
    shutil.rmtree(beside, ignore_errors=True)
    with tarfile.open(archive) as tar:
        tar.extractall(beside, filter="data")
    (beside / "empreinte").write_text(wanted["sha256"], encoding="utf-8")
    shutil.rmtree(TEXTS, ignore_errors=True)
    beside.replace(TEXTS)
    if not given:
        archive.unlink()


def qdrant() -> None:
    wanted = PINNED["qdrant"]
    mark = HOME / "qdrant" / "version"
    if QDRANT.exists() and mark.exists() and mark.read_text() == wanted["version"]:
        return
    name = wanted["files"][f"{sys.platform}-{platform.machine().lower()}"]
    archive = HOME / name["file"]
    base = "https://github.com/qdrant/qdrant/releases/download"
    fetch(f"{base}/v{wanted['version']}/{name['file']}", name["sha256"], archive)
    if name["file"].endswith(".zip"):
        with zipfile.ZipFile(archive) as opened:
            opened.extract(QDRANT.name, QDRANT.parent)
    else:
        with tarfile.open(archive) as opened:
            opened.extract(QDRANT.name, QDRANT.parent, filter="data")
    mark.write_text(wanted["version"])
    archive.unlink()


def models() -> None:
    from fastembed.sparse.bm25 import Bm25
    from huggingface_hub import snapshot_download

    from src.indexing.embeddings import SPARSE_LANGUAGE, SPARSE_MODEL

    for name, (revision, files) in MODELS.items():
        say(f"     {name}")
        snapshot_download(name, revision=PINNED["model-versions"][revision], allow_patterns=files)
    Bm25(model_name=SPARSE_MODEL, language=SPARSE_LANGUAGE, disable_stemmer=True)


def restore(url: str) -> None:
    """Gives the index of the archive to Qdrant, unless it already has it."""
    mark = HOME / "qdrant" / "index-de"
    wanted = PINNED["archive"]["sha256"]
    with httpx.Client(base_url=url, timeout=300, trust_env=False) as client:
        if not (mark.exists() and mark.read_text() == wanted):
            with (TEXTS / "index.snapshot").open("rb") as snapshot:
                client.post(
                    f"/collections/{COLLECTION_NAME}/snapshots/upload",
                    params={"priority": "snapshot", "wait": "true"},
                    files={"snapshot": snapshot},
                ).raise_for_status()
        info = client.get(f"/collections/{COLLECTION_NAME}").raise_for_status().json()["result"]
    if info["points_count"] != PINNED["archive"]["passages"]:
        raise RuntimeError("L'index est incomplet.")
    mark.write_text(wanted)


async def try_searches(url: str) -> list[float]:
    """Seconds taken by each search; the first call, not counted, waits for the models."""
    import time

    from mcp import Client

    times = []
    async with Client(url) as client:
        for query in ["la durée", *TRIALS]:
            began = time.perf_counter()
            result = await client.call_tool("search", {"queries": [{"query": query}]})
            if result.is_error or not result.structured_content["passages"]:
                raise RuntimeError(f"La recherche ne répond pas : {result.content}")
            times.append(time.perf_counter() - began)
    return times[1:]


def main() -> None:
    READY.unlink(missing_ok=True)
    say("\n2/4  Textes et index (environ 100 Mo), Qdrant (environ 30 Mo)…")
    texts()
    qdrant()
    say("\n3/4  Modèles de recherche (4,6 Go : le plus long)…")
    say("     La progression peut sembler arrêtée plusieurs minutes : laissez faire.")
    models()
    say("\n4/4  Premières recherches, pour vérifier…")
    try:
        url = bergson.start_qdrant()
        restore(url)
        times = asyncio.run(try_searches(bergson.start_search(bergson.settings(url))))
    finally:
        bergson.stop_all()
    READY.write_text("", encoding="utf-8")
    usual = statistics.median(times)
    say(f"     Une recherche prend environ {usual:.0f} s ici.")
    # 14 searches, the most seen in an inquiry; some 3 minutes of Claude's own work
    minutes = 3 + 14 * usual / 60
    say(f"     Une enquête fournie devrait prendre environ {minutes:.0f} min.")
    if minutes > 18:
        say("     Attention : une enquête s'arrête à 20 minutes. Fermez les autres programmes.")


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, OSError, httpx.HTTPError) as error:
        sys.exit(f"\nErreur : {error}")

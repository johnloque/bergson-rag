"""Make the archive that `uv run bergson.py installer` downloads: index, prepared data, built page.

Usage: uv run --group mcp python -m scripts.make_archive [--number 1]
Requires Qdrant with the built index (QDRANT_URL, default http://localhost:6333), data/processed
with the lexicon and the word vectors, and Node for the page (npm ci in frontend/).

The index is only read, point by point, and copied to a Qdrant of its own, started for the time of
the copy: no snapshot is asked of the first one, which would write in its storage. Writes in dist/
and prints the lines to put in pyproject.toml. Publishing the archive is another step, by hand.
"""

from __future__ import annotations

import argparse
import gzip
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = os.environ.get("QDRANT_URL", "http://localhost:6333")
PROCESSED = ROOT / "data" / "processed"
# What the tools read; the rest of data/processed only serves to build these
KEPT = ["chunks/*.json", "lexicon/*", "fasttext/vectors.npy", "fasttext/words.json"]
LICENCES = """\
Contenu de cette archive et licences

index.snapshot, processed/chunks, processed/lexicon
    Tirés des œuvres d'Henri Bergson (1859-1941), dans le domaine public en France, d'après le texte
    numérique des « Classiques des sciences sociales » (UQAC), http://classiques.uqac.ca/, repris
    par https://classiques.uqam.ca/. Pages d'origine :
    http://classiques.uqac.ca/classiques/bergson_henri/
        essai_conscience_immediate/conscience_imm.html
        matiere_et_memoire/matiere_et_memoire.html
        le_rire/le_rire.html
        evolution_creatrice/evolution_creatrice.html
        energie_spirituelle/energie_spirituelle.html
        duree_simultaneite/duree.html
        deux_sources_morale/deux_sources_morale.html
        pensee_mouvant/pensee_mouvant.html

processed/fasttext
    Vecteurs de mots tirés de cc.fr.300, publié par fastText, réduits aux mots utiles à l'outil et
    convertis en demi-précision. Source : https://fasttext.cc/docs/en/crawl-vectors.html
    E. Grave, P. Bojanowski, P. Gupta, A. Joulin, T. Mikolov, « Learning Word Vectors for 157
    Languages », LREC 2018.
    Licence : Creative Commons Attribution - Partage dans les mêmes conditions 3.0
    (CC BY-SA 3.0), https://creativecommons.org/licenses/by-sa/3.0/
    Ces deux fichiers restent sous cette licence.

page
    Construite depuis le code du projet, sous licence MIT. Les bibliothèques et les
    polices qu'elle contient gardent leurs propres licences, dont le texte est dans
    page/licences.md.
    Les deux portraits en carrés sont dessinés d'après des photographies du domaine public :
    Pierre Petit, 1878 ; Henri Manuel, sans date (Library of Congress, ggbain.38388).
"""


def points(client) -> dict:
    found, offset = {}, None
    while True:
        page, offset = client.scroll(
            "bergson_chunks", limit=256, offset=offset, with_payload=True, with_vectors=True
        )
        found |= {p.id: p for p in page}
        if offset is None:
            return found


def copy_index(to: Path) -> int:
    """The points of the source in a new collection, checked one by one, then its snapshot."""
    import httpx
    from qdrant_client import QdrantClient, models

    import bergson
    from scripts import prepare_installation
    from src.indexing.qdrant_index import COLLECTION_NAME, ensure_collection

    source = points(QdrantClient(url=SOURCE))
    prepare_installation.qdrant()
    try:
        url = bergson.start_qdrant()
        client = QdrantClient(url=url, timeout=300)
        ensure_collection(client)
        rows = [
            models.PointStruct(id=p.id, vector=p.vector, payload=p.payload) for p in source.values()
        ]
        for start in range(0, len(rows), 256):
            client.upsert(COLLECTION_NAME, rows[start : start + 256], wait=True)
        copied = points(client)
        for id, point in source.items():
            same = copied[id].payload == point.payload and copied[id].vector == point.vector
            if not same:
                sys.exit(f"FAIL: point {id} is not the same once copied")
        name = client.create_snapshot(COLLECTION_NAME).name
        with httpx.stream("GET", f"{url}/collections/{COLLECTION_NAME}/snapshots/{name}") as got:
            got.raise_for_status()
            with to.open("wb") as file:
                for piece in got.iter_bytes():
                    file.write(piece)
    finally:
        bergson.stop_all()
    return len(source)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--number", default="1", help="of the archive, in its name and its address")
    number = parser.parse_args().number
    with tempfile.TemporaryDirectory(prefix="bergson-archive-") as folder:
        work, content = Path(folder), Path(folder) / "contenu"
        content.mkdir()
        os.environ["BERGSON_INSTALLATION"] = str(work / "qdrant-seul")  # read by bergson.py
        count = copy_index(content / "index.snapshot")
        for pattern in KEPT:
            files = sorted(PROCESSED.glob(pattern))
            if not files:
                sys.exit(f"FAIL: nothing at {PROCESSED / pattern}")
            for file in files:
                to = content / "processed" / file.relative_to(PROCESSED)
                to.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(file, to)
        # An empty address: the page asks the one it comes from
        subprocess.run(
            [shutil.which("npx") or "npx", "vite", "build", "--outDir", str(content / "page")],
            cwd=ROOT / "frontend",
            env={**os.environ, "VITE_API_BASE": ""},
            check=True,
        )
        if not (content / "page" / "licences.md").exists():
            sys.exit("FAIL: Vite wrote no report on the licences (frontend/vite.config.ts)")
        (content / "LICENCES.txt").write_text(LICENCES, encoding="utf-8")
        name = f"bergson-textes-{number}.tar.gz"
        archive = ROOT / "dist" / name
        archive.parent.mkdir(exist_ok=True)

        def anonymous(info: tarfile.TarInfo) -> tarfile.TarInfo:
            info.uid = info.gid = 0
            info.uname = info.gname = ""
            return info

        with gzip.open(archive, "wb", compresslevel=6) as packed:
            with tarfile.open(fileobj=packed, mode="w") as tar:
                for path in sorted(content.iterdir()):
                    tar.add(path, arcname=path.name, filter=anonymous)
    from scripts.prepare_installation import digest

    base = "https://github.com/johnloque/bergson-rag/releases/download"
    print(f"\n{archive.relative_to(ROOT)}: {archive.stat().st_size / 1e6:.0f} MB\n")
    print(f'[tool.bergson.archive]\nurl = "{base}/textes-{number}/{name}"')
    print(f'sha256 = "{digest(archive)}"\npassages = {count}')


if __name__ == "__main__":
    main()

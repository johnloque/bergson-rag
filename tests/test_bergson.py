"""Installing, starting and stopping (bergson.py) with stand-ins: no model, no download."""

from __future__ import annotations

import socket
import sys
import tarfile

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import bergson
from scripts import prepare_installation as prepare
from src.api.main import serve_page

SERVER = (
    "import http.server, sys\n"
    "class H(http.server.BaseHTTPRequestHandler):\n"
    "    def do_GET(self): self.send_response(200); self.end_headers()\n"
    "http.server.HTTPServer(('127.0.0.1', int(sys.argv[1])), H).serve_forever()\n"
)


@pytest.fixture(autouse=True)
def home(monkeypatch, tmp_path):
    before = bergson.HOME
    for name in ("HOME", "TEXTS", "LOGS", "STATE", "READY"):
        monkeypatch.setattr(bergson, name, tmp_path / getattr(bergson, name).relative_to(before))
    for name in ("HOME", "TEXTS"):
        monkeypatch.setattr(prepare, name, getattr(bergson, name))
    yield tmp_path
    bergson.stop_all()


def serve(name: str) -> int:
    (port,) = bergson.free_ports(1)
    bergson.start(name, [sys.executable, "-c", SERVER, str(port)], {}, port)
    bergson.wait_for(name, f"http://127.0.0.1:{port}/")
    return port


def test_what_is_started_is_stopped_and_nothing_else():
    ports = [serve(name) for name in ("qdrant", "recherche", "page")]
    kept = bergson.state()["programs"]
    other = kept["page"] | {"started": "another time"}  # a reused pid
    bergson.STATE.write_text(bergson.json.dumps({"programs": kept | {"page": other}}))
    assert bergson.stop_all()
    assert [bergson.taken(port) for port in ports] == [False, False, True]
    bergson.STATE.write_text(bergson.json.dumps({"programs": kept}))
    assert bergson.stop_all() and not bergson.taken(ports[2])
    assert not bergson.stop_all()


def test_a_program_that_does_not_start_shows_its_last_words():
    bergson.start("page", [sys.executable, "-c", "raise SystemExit('pas de texte')"], {}, 9)
    with pytest.raises(RuntimeError, match="pas de texte"):
        bergson.wait_for("page", "http://127.0.0.1:9/")


def test_a_port_held_by_another_program_is_seen():
    with socket.create_server(("127.0.0.1", 0)) as held:
        assert bergson.taken(held.getsockname()[1])
    assert len(set(bergson.free_ports(4))) == 4


def test_claude_missing_or_signed_out_is_said_in_french(monkeypatch, tmp_path):
    monkeypatch.setenv("BERGSON_CLAUDE", "no-such-program")
    monkeypatch.setattr(bergson.Path, "home", lambda: tmp_path)
    monkeypatch.setattr(bergson.shutil, "which", lambda name: None)
    assert "introuvable" in bergson.claude_problem()
    monkeypatch.setattr(bergson.shutil, "which", lambda name: "C:\\npm\\claude.cmd")
    assert "native" in bergson.claude_problem()
    monkeypatch.setattr(bergson, "find_claude", lambda: sys.executable)  # refuses « auth status »
    assert "pas connecté" in bergson.claude_problem()


def archive(folder, monkeypatch, sha256=None) -> None:
    (folder / "page.txt").write_text("la page", encoding="utf-8")
    made = folder / "a.tar.gz"
    with tarfile.open(made, "w:gz") as tar:
        tar.add(folder / "page.txt", arcname="page.txt")
    monkeypatch.setenv("BERGSON_ARCHIVE", str(made))
    wanted = {"sha256": sha256 or prepare.digest(made), "url": "", "passages": 1}
    monkeypatch.setitem(prepare.PINNED, "archive", wanted)


def test_the_archive_is_opened_once_and_refused_when_it_is_another(monkeypatch, tmp_path):
    archive(tmp_path, monkeypatch)
    prepare.texts()
    page = bergson.TEXTS / "page.txt"
    assert page.read_text(encoding="utf-8") == "la page"
    page.write_text("kept", encoding="utf-8")
    prepare.texts()
    assert page.read_text(encoding="utf-8") == "kept"
    archive(tmp_path, monkeypatch, sha256="0" * 64)
    with pytest.raises(RuntimeError, match="refusé"):
        prepare.texts()
    assert page.exists()


def test_every_system_has_its_qdrant():
    files = prepare.PINNED["qdrant"]["files"]
    assert set(files) == {f"{system}-{kind.lower()}" for system, kind in bergson.SYSTEMS}


def test_the_page_and_its_api_share_one_address(tmp_path):
    folder = tmp_path / "page"
    (folder / "assets").mkdir(parents=True)
    (folder / "index.html").write_text("<p>accueil</p>")
    (folder / "assets" / "a.js").write_text("1")
    (tmp_path / "secret").write_text("secret")
    app = FastAPI()
    app.get("/conversations")(lambda: [])
    serve_page(app, folder)
    here = TestClient(app, base_url="http://127.0.0.1:8765")
    assert here.get("/conversations").json() == []
    assert "accueil" in here.get("/").text and "accueil" in here.get("/c/3").text
    assert here.get("/assets/a.js").headers["content-type"].startswith("text/javascript")
    assert here.get("/assets/gone.js").status_code == 404
    assert "secret" not in here.get("/%2e%2e/secret").text
    # A site that gave its own name the address of this computer
    assert here.get("/conversations", headers={"host": "ailleurs.example"}).status_code == 400

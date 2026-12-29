# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Install, start and stop the tool at home, on Windows, macOS and Linux.

Usage: uv run bergson.py installer | lancer | arreter

Standard library only, and run by uv apart from the project: the checks come before anything is
downloaded. The rest of the installation needs the libraries: scripts/prepare_installation.py.

Everything is kept in `installation/`: libraries, models, index, conversations and inquiries.
Nothing is shared with a development setup in the same folder (data/, .venv, Qdrant in Docker). The
three programs listen on this computer only; the reader sees one address, that of the page.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

from src.api.guard import background_options, end, started_at

ROOT = Path(__file__).resolve().parent
HOME = Path(os.environ.get("BERGSON_INSTALLATION") or ROOT / "installation").resolve()
WINDOWS = sys.platform == "win32"
PYTHON = HOME / "env" / ("Scripts/python.exe" if WINDOWS else "bin/python")
QDRANT = HOME / "qdrant" / ("qdrant.exe" if WINDOWS else "qdrant")
TEXTS = HOME / "textes"  # the archive, opened
LOGS = HOME / "journaux"
STATE = HOME / "etat.json"
READY = HOME / "pret"  # written once a real search has answered
PAGE_PORT = 8765
DISK_GB = 10
MEMORY_GB = 16
START_SECONDS = 120
STOP_SECONDS = 10
CLAUDE_HELP = "https://code.claude.com/docs/fr/setup"
VC_REDIST = "https://aka.ms/vs/17/release/vc_redist.x64.exe"
SYSTEMS = {
    ("win32", "AMD64"), ("darwin", "arm64"), ("linux", "x86_64"), ("linux", "aarch64"),
}  # fmt: skip


def say(text: str) -> None:
    print(text, flush=True)


# --- What the computer needs ---------------------------------------------------------------------


def memory_gb() -> float:
    if not WINDOWS:
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 1024**3
    import ctypes

    class Status(ctypes.Structure):
        _fields_ = [("size", ctypes.c_uint32), ("load", ctypes.c_uint32)] + [
            (name, ctypes.c_uint64) for name in ("total", "free", "a", "b", "c", "d", "e")
        ]

    status = Status(size=ctypes.sizeof(Status))
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
    return status.total / 1024**3


def find_claude() -> str | None:
    """The program itself. `claude.cmd`, left by an installation through Node, cannot be given the
    instructions of the inquiry: Windows would cut them at the first line."""
    name = os.environ.get("BERGSON_CLAUDE") or "claude"
    if name.endswith(".py"):  # the stand-in of the tests
        return str(Path(name).resolve())
    usual = Path.home() / ".local" / "bin" / ("claude.exe" if WINDOWS else "claude")
    for found in (shutil.which(name), str(usual)):
        if found and Path(found).is_file() and not found.lower().endswith((".cmd", ".bat")):
            return found
    return None


def claude_problem() -> str | None:
    claude = find_claude()
    if claude is None:
        if shutil.which("claude"):
            return (
                "Claude Code est installé, mais dans une forme que l'outil ne peut pas appeler.\n"
                f"  Installez la version « native » : {CLAUDE_HELP}"
            )
        return (
            f"Claude Code est introuvable.\n  Installez-le : {CLAUDE_HELP}\n"
            "  Puis fermez cette fenêtre, ouvrez-en une autre et recommencez."
        )
    if claude.endswith(".py"):
        return None
    try:
        code = subprocess.run(
            [claude, "auth", "status"], capture_output=True, stdin=subprocess.DEVNULL, timeout=60
        ).returncode
    except (OSError, subprocess.TimeoutExpired):
        return f"Claude Code est installé mais ne répond pas.\n  Réinstallez-le : {CLAUDE_HELP}"
    if code:
        return (
            "Claude Code est installé, mais n'est pas connecté à votre compte.\n"
            "  Tapez « claude », suivez les indications pour vous connecter, puis recommencez."
        )
    return None


def problems() -> tuple[list[str], list[str]]:
    """What prevents the installation, and what only deserves a warning."""
    blocking, warnings = [], []
    if (sys.platform, platform.machine()) not in SYSTEMS:
        why = (
            f"Cet ordinateur ({platform.system()}, {platform.machine()}) n'est pas pris en charge."
        )
        if sys.platform == "darwin":
            why += "\n  Les Mac à puce Intel ne le sont plus par une bibliothèque nécessaire."
        blocking.append(why)
    if WINDOWS:
        system = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32"
        if not all((system / f).exists() for f in ("msvcp140.dll", "vcruntime140_1.dll")):
            blocking.append(
                "Il manque un composant de Windows, « Microsoft Visual C++ Redistributable ».\n"
                f"  Téléchargez-le chez Microsoft et installez-le : {VC_REDIST}"
            )
    if problem := claude_problem():
        blocking.append(problem)
    free = shutil.disk_usage(ROOT).free / 1024**3
    if free < DISK_GB and not READY.exists():
        blocking.append(f"Il faut {DISK_GB} Go libres sur le disque, il en reste {free:.0f}.")
    memory = memory_gb()
    if memory < MEMORY_GB - 1:  # part of it is often kept by the system
        warnings.append(
            f"Cet ordinateur a {memory:.0f} Go de mémoire ; {MEMORY_GB} sont conseillés. "
            "Les recherches peuvent être lentes : fermez les autres programmes."
        )
    return blocking, warnings


# --- The three programs --------------------------------------------------------------------------


def taken(port: int) -> bool:
    with socket.socket() as probe:
        probe.settimeout(1)
        if probe.connect_ex(("127.0.0.1", port)) == 0:
            return True
    try:
        with socket.socket() as probe:
            if not WINDOWS:  # a page just stopped leaves its port in waiting, yet free to take
                probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            probe.bind(("127.0.0.1", port))
    except OSError:
        return True
    return False


def free_ports(count: int) -> list[int]:
    """Held together while they are chosen, so that no two are the same."""
    held = [socket.socket() for _ in range(count)]
    try:
        for one in held:
            one.bind(("127.0.0.1", 0))
        return [one.getsockname()[1] for one in held]
    finally:
        for one in held:
            one.close()


def state() -> dict:
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def alive(program: dict | None) -> bool:
    return bool(program) and started_at(program["pid"]) == program["started"] != ""


def start(
    name: str, command: list[str], env: dict[str, str], port: int, folder: Path = ROOT
) -> None:
    """Starts a program apart from the terminal and keeps its name, to stop that one only."""
    LOGS.mkdir(parents=True, exist_ok=True)
    with (LOGS / f"{name}.log").open("w", encoding="utf-8") as log:
        process = subprocess.Popen(
            command, cwd=folder, env={**os.environ, **env}, stdin=subprocess.DEVNULL, stdout=log,
            stderr=subprocess.STDOUT, **background_options(),
        )  # fmt: skip
    kept = state()
    kept.setdefault("programs", {})[name] = {
        "pid": process.pid,
        "started": started_at(process.pid),
        "port": port,
    }
    STATE.write_text(json.dumps(kept), encoding="utf-8")


def wait_for(name: str, url: str) -> None:
    """Until the program answers; its last words if it does not."""
    direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    deadline = time.monotonic() + START_SECONDS
    while time.monotonic() < deadline:
        try:
            direct.open(url, timeout=5).close()
            return
        except urllib.error.HTTPError:  # it answers, if only to refuse
            return
        except OSError:
            if not alive(state()["programs"][name]):
                break
            time.sleep(0.3)
    log = LOGS / f"{name}.log"
    last = log.read_text(encoding="utf-8", errors="replace").splitlines()[-15:]
    raise RuntimeError("\n".join([*last, f"« {name} » n'a pas démarré. Journal : {log}"]))


def start_qdrant() -> str:
    http, grpc = free_ports(2)
    folder = HOME / "qdrant"
    env = {
        "QDRANT__SERVICE__HOST": "127.0.0.1",
        "QDRANT__SERVICE__HTTP_PORT": str(http),
        "QDRANT__SERVICE__GRPC_PORT": str(grpc),
        "QDRANT__STORAGE__STORAGE_PATH": str(folder / "index"),
        "QDRANT__STORAGE__SNAPSHOTS_PATH": str(folder / "copies"),
        "QDRANT__TELEMETRY_DISABLED": "true",
    }
    start("qdrant", [str(QDRANT)], env, http, folder)
    url = f"http://127.0.0.1:{http}"
    wait_for("qdrant", f"{url}/healthz")
    return url


def settings(qdrant_url: str) -> dict[str, str]:
    """What the search and the page read in their environment: this installation, not another."""
    local = "127.0.0.1,localhost"
    return {
        "QDRANT_URL": qdrant_url,
        "BERGSON_PROCESSED": str(TEXTS / "processed"),
        "BERGSON_TRACES": str(HOME / "enquetes"),
        "BERGSON_DB_PATH": str(HOME / "conversations.db"),
        "HF_HOME": str(HOME / "modeles"),
        "HF_HUB_OFFLINE": "1",
        "FASTEMBED_CACHE_PATH": str(HOME / "modeles" / "fastembed"),
        "PYTHONUTF8": "1",
        "NO_PROXY": local,
        "no_proxy": local,
    }


def start_search(env: dict[str, str]) -> str:
    """The models go on loading after it answers: the first search waits for them."""
    (port,) = free_ports(1)
    start(
        "recherche",
        [str(PYTHON), "-m", "src.mcp_server.main", "--http", "--port", str(port)]
        + ["--traces", env["BERGSON_TRACES"]],
        env,
        port,
    )
    url = f"http://127.0.0.1:{port}/mcp"
    wait_for("recherche", url)
    return url


def start_page(env: dict[str, str], mcp_url: str) -> str:
    port = PAGE_PORT
    if taken(port):
        (port,) = free_ports(1)
        say(f"Le port {PAGE_PORT} est pris par un autre programme : l'outil utilise le {port}.")
    env = env | {
        "BERGSON_PAGE": str(TEXTS / "page"),
        "BERGSON_MCP_URL": mcp_url,
        "BERGSON_CHAT_ENGINE": "claude",
        "BERGSON_CLAUDE": find_claude() or "claude",
    }
    # Three seconds for the streams still open, then the page goes, and an inquiry with it
    options = ["--host", "127.0.0.1", "--port", str(port), "--timeout-graceful-shutdown", "3"]
    start("page", [str(PYTHON), "-m", "uvicorn", "src.api.main:app", *options], env, port)
    url = f"http://127.0.0.1:{port}"
    wait_for("page", f"{url}/conversations")
    return url


def stop_all() -> bool:
    """The page first, and an inquiry with it: it is counted in the subscription. Only programs this
    installation started are stopped."""
    programs = state().get("programs", {})
    running = [programs[n] for n in ("page", "recherche", "qdrant") if alive(programs.get(n))]
    for program in running:
        end(program["pid"])
        deadline = time.monotonic() + STOP_SECONDS
        while alive(program):
            if time.monotonic() > deadline:
                end(program["pid"], by_force=True)
                deadline = float("inf")
            time.sleep(0.1)
        # On Windows the python of a virtual environment only starts the real one, which ends just
        # after it: the port is freed a moment later
        deadline = time.monotonic() + STOP_SECONDS
        while taken(program["port"]) and time.monotonic() < deadline:
            time.sleep(0.1)
    STATE.unlink(missing_ok=True)
    return bool(running)


# --- The three commands --------------------------------------------------------------------------


def install() -> None:
    say("Vérification de l'ordinateur…")
    blocking, warnings = problems()
    for text in warnings:
        say(f"Attention. {text}")
    if blocking:
        say("\nL'installation ne peut pas commencer :\n")
        for text in blocking:
            say(f"- {text}")
        sys.exit(1)
    if stop_all():
        say("L'outil était lancé : il est arrêté le temps de l'installation.")
    say("Tout est en ordre.\n\n1/4  Bibliothèques (environ 1 Go à télécharger)…")
    uv = os.environ.get("UV") or shutil.which("uv") or "uv"
    env = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}
    sync = subprocess.run(
        [uv, "sync", "--frozen", "--no-dev", "--group", "mcp"],
        cwd=ROOT,
        env=env | {"UV_PROJECT_ENVIRONMENT": str(HOME / "env")},
    )
    again = "Relancez la même commande : ce qui est déjà téléchargé est gardé."
    if sync.returncode:
        sys.exit(f"\nLes bibliothèques n'ont pas pu être installées. {again}")
    env |= settings("")  # where the models go: read by the libraries as soon as they are imported
    del env["HF_HUB_OFFLINE"]
    # Nothing that would worry the reader: no account is needed there
    env |= {"HF_HUB_VERBOSITY": "error", "HF_HUB_DISABLE_SYMLINKS_WARNING": "1"}
    if subprocess.run(
        [str(PYTHON), "-m", "scripts.prepare_installation"], cwd=ROOT, env=env
    ).returncode:
        sys.exit(f"\nL'installation n'est pas terminée. {again}")
    say("\nL'outil est installé. Pour le lancer :\n\n    uv run bergson.py lancer\n")


def launch(browser: bool) -> None:
    if not READY.exists():
        sys.exit("L'outil n'est pas encore installé. Tapez : uv run bergson.py installer")
    kept = state()
    programs = kept.get("programs", {})
    if len(programs) == 3 and all(alive(p) for p in programs.values()) and "address" in kept:
        say(f"L'outil est déjà lancé : {kept['address']}")
    else:
        stop_all()  # what a launch cut short may have left
        if problem := claude_problem():
            sys.exit(problem)
        say("Lancement…")
        try:
            index = start_qdrant()
            env = settings(index)
            search = start_search(env)
            address = start_page(env, search)
        except BaseException as error:  # nothing half started is left behind, Ctrl-C included
            stop_all()
            sys.exit(f"\n{error}\n\nL'outil n'a pas pu être lancé.")
        STATE.write_text(
            json.dumps(state() | {"address": address, "search": search, "index": index}),
            encoding="utf-8",
        )
        kept = state()
        say(
            f"\nL'outil est lancé : {address}\n\n"
            "Vous pouvez fermer cette fenêtre. Pour l'arrêter et libérer la mémoire :\n\n"
            "    uv run bergson.py arreter\n"
        )
    if browser:
        webbrowser.open(kept["address"])


def main() -> None:
    for stream in (sys.stdout, sys.stderr):  # Windows would stop at the first accent it lacks
        stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(
        prog="uv run bergson.py", description="Installer, lancer ou arrêter l'outil."
    )
    parser.add_argument("commande", choices=["installer", "lancer", "arreter", "arrêter"])
    parser.add_argument("--sans-navigateur", action="store_true", help="lancer sans ouvrir la page")
    asked = parser.parse_args()
    if asked.commande == "installer":
        install()
    elif asked.commande == "lancer":
        launch(browser=not asked.sans_navigateur)
    else:
        say("L'outil est arrêté." if stop_all() else "L'outil n'était pas lancé.")


if __name__ == "__main__":
    main()

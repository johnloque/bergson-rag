#!/usr/bin/env -S uv run --quiet --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml"]
# ///
"""Shared parsing and model for the brain/ memory.

Loads SCHEMA.md (machine-readable YAML block), scans the brain tree, parses the front matter of every
file and registers every id. Validation lives in check.py, rendering in generate.py.
"""

from __future__ import annotations

import datetime as dt
import re
import subprocess
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

FM_RE = re.compile(r"\A---\n(.*?)\n---[ \t]*(?:\n(.*))?\Z", re.S)
SCHEMA_RE = re.compile(r"<!-- schema:begin -->\s*```yaml\n(.*?)```\s*<!-- schema:end -->", re.S)
ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
JOURNAL_RE = re.compile(r"^journal/(\d{4})/(\d{2})/(\d{4})-(\d{2})-(\d{2})\.md$")

GENERATED = {"INDEX.md": "index", "ROADMAP.md": "roadmap", "BACKLOG.md": "backlog"}
SPECIAL = {"PROJECT.md": "project", "HOT.md": "hot"}
IGNORED_ROOT_FILES = {"AGENTS.md", "SCHEMA.md"}
RESERVED_WIKI_DIRS = ("registries", "sources", "tasks")


@dataclass
class Issue:
    level: str  # ERROR | WARN | CAND
    code: str
    path: str
    msg: str

    def __str__(self) -> str:
        return f"{self.path}: {self.level} {self.code} {self.msg}"


@dataclass
class Doc:
    rel: Path
    kind: str  # note | source | task | registry | journal | project | hot | generated | unknown
    fm: dict | None
    body: str
    raw: str

    @property
    def relstr(self) -> str:
        return self.rel.as_posix()


def to_date(value: Any) -> dt.date | None:
    if isinstance(value, dt.datetime):
        return value.date()
    if isinstance(value, dt.date):
        return value
    if isinstance(value, str) and DATE_RE.match(value):
        try:
            return dt.date.fromisoformat(value)
        except ValueError:
            return None
    return None


def slugify(text: str, max_len: int = 50) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text.lower()).strip("-")
    return text[:max_len].strip("-") or "item"


def split_frontmatter(text: str) -> tuple[dict | None, str]:
    m = FM_RE.match(text)
    if not m:
        return None, text
    data = yaml.safe_load(m.group(1))
    if not isinstance(data, dict):
        raise ValueError("front matter is not a mapping")
    return data, m.group(2) or ""


def dump_document(fm: dict, body: str) -> str:
    dumped = yaml.safe_dump(
        fm, sort_keys=False, allow_unicode=True, default_flow_style=False, width=100
    )
    return f"---\n{dumped.rstrip()}\n---\n{body}"


def load_schema(root: Path) -> dict:
    path = root / "SCHEMA.md"
    if not path.exists():
        raise FileNotFoundError(f"SCHEMA.md not found in {root}")
    m = SCHEMA_RE.search(path.read_text(encoding="utf-8"))
    if not m:
        raise ValueError(
            "SCHEMA.md has no <!-- schema:begin --> ... <!-- schema:end --> yaml block"
        )
    return yaml.safe_load(m.group(1))


def _is_memory_file(root: Path, p: Path) -> bool:
    rel = p.relative_to(root)
    return p.suffix == ".md" and not (
        rel.parts[0] in (".hooks", "deliverables")
        or (len(rel.parts) == 1 and (rel.name in GENERATED or rel.name == "HOT.md"))
    )


def _git(root: Path, *args: str) -> str | None:
    try:
        out = subprocess.run(
            ["git", "-C", str(root), *args], capture_output=True, text=True, check=True
        )
    except (OSError, subprocess.CalledProcessError):
        return None
    return out.stdout


def _changed_since_hot_git(root: Path, hot: Path) -> list[Path] | None:
    """Memory files changed since HOT.md was written, from git history; None outside a git work tree.

    HOT.md uncommitted: it was written in the working tree, so only uncommitted files edited after it count.
    HOT.md committed: files changed by commits after its last commit, plus uncommitted files.
    Checkouts, merges and pulls rewrite mtimes without changing content, so they are not counted.
    """
    top = _git(root, "rev-parse", "--show-toplevel")
    status = _git(root, "status", "--porcelain", "--untracked-files=all", "--", ".")
    if top is None or status is None:
        return None
    top_path = Path(top.strip())
    dirty = {top_path / line[3:].split(" -> ")[-1].strip('"') for line in status.splitlines()}
    dirty = {p for p in dirty if p.exists()}
    if hot.resolve() in {p.resolve() for p in dirty}:
        mtime = hot.stat().st_mtime
        paths = {p for p in dirty if p.stat().st_mtime > mtime}
    else:
        last = _git(root, "log", "-1", "--format=%H", "--", str(hot))
        if not last or not last.strip():
            return None
        names = _git(root, "log", "--name-only", "--format=", f"{last.strip()}..HEAD", "--", ".")
        if names is None:
            return None
        paths = dirty | {top_path / n for n in names.splitlines() if n}
    return [p for p in paths if p.exists() and _is_memory_file(root, p.resolve())]


def changed_since_hot(root: Path) -> list[Path]:
    """Memory files changed since HOT.md was written (generated files, hooks and deliverables excluded), oldest first.

    Uses git history when the brain is in a git work tree, file mtimes otherwise.
    """
    hot = root / "HOT.md"
    if not hot.exists():
        return []
    root = root.resolve()
    changed = _changed_since_hot_git(root, hot.resolve())
    if changed is None:
        mtime = hot.stat().st_mtime
        changed = [
            p for p in root.rglob("*.md") if _is_memory_file(root, p) and p.stat().st_mtime > mtime
        ]
    return sorted(changed, key=lambda p: p.stat().st_mtime)


def find_brain(start: str | None = None) -> Path:
    """Locate the brain root: explicit path, parent of .hooks/, ./brain or the current directory."""
    candidates = []
    if start:
        candidates.append(Path(start))
    here = Path(__file__).resolve().parent
    if here.name == ".hooks":
        candidates.append(here.parent)
    candidates += [Path.cwd() / "brain", Path.cwd()]
    for c in candidates:
        if (c / "SCHEMA.md").exists():
            return c.resolve()
    raise FileNotFoundError("brain directory not found (use --brain)")


def classify(rel: Path) -> str | None:
    parts = rel.parts
    if parts[0].startswith(".") or parts[0] == "deliverables":
        return None
    if len(parts) == 1:
        if rel.name in IGNORED_ROOT_FILES:
            return None
        if rel.name in GENERATED:
            return "generated"
        if rel.name in SPECIAL:
            return SPECIAL[rel.name]
        return "unknown"
    if parts[0] == "journal":
        return "journal"
    if parts[0] == "wiki":
        if len(parts) >= 3 and parts[1] == "registries":
            return "registry"
        if len(parts) >= 3 and parts[1] == "sources":
            return "source"
        if len(parts) >= 3 and parts[1] == "tasks":
            return "task"
        return "note"
    return "unknown"


class Brain:
    def __init__(self, root: str | Path):
        self.root = Path(root).resolve()
        self.schema = load_schema(self.root)
        self.docs: list[Doc] = []
        self.issues: list[Issue] = []
        # id -> (type name, front matter or entry dict, relative path string)
        self.ids: dict[str, tuple[str, dict, str]] = {}
        self.entities: dict[str, dict] = {}
        self._load()

    # ---- schema helpers -------------------------------------------------
    @property
    def entity_types(self) -> dict:
        return self.schema.get("entity_types", {})

    @property
    def note_types(self) -> dict:
        return self.schema.get("note_types", {})

    def category(self, typename: str) -> str:
        if typename in self.entity_types:
            return "entity"
        if typename in self.note_types:
            return "note"
        if typename in ("source", "task"):
            return typename
        return "unknown"

    def issue(self, level: str, code: str, path: str, msg: str) -> None:
        self.issues.append(Issue(level, code, path, msg))

    # ---- loading --------------------------------------------------------
    def _load(self) -> None:
        for p in sorted(self.root.rglob("*.md")):
            rel = p.relative_to(self.root)
            kind = classify(rel)
            if kind is None:
                continue
            raw = p.read_text(encoding="utf-8")
            fm: dict | None = None
            body = raw
            try:
                fm, body = split_frontmatter(raw)
            except (yaml.YAMLError, ValueError) as exc:
                self.issue(
                    "ERROR",
                    "E001",
                    rel.as_posix(),
                    f"cannot parse front matter: {str(exc).splitlines()[0]}",
                )
            else:
                if fm is None and kind != "unknown":
                    self.issue("ERROR", "E001", rel.as_posix(), "missing front matter")
            if kind == "unknown":
                self.issue("WARN", "W002", rel.as_posix(), "file outside the known layout")
            self.docs.append(Doc(rel, kind, fm, body, raw))
        self._register()

    def _register_id(self, ident: Any, typename: str, data: dict, path: str) -> None:
        if not isinstance(ident, str):
            return
        if ident in self.ids:
            self.issue(
                "ERROR", "E010", path, f"duplicate id '{ident}' (also in {self.ids[ident][2]})"
            )
            return
        self.ids[ident] = (typename, data, path)

    def _register(self) -> None:
        for d in self.docs:
            if d.fm is None:
                continue
            path = d.relstr
            if d.kind == "registry":
                etype = d.fm.get("entity_type")
                entries = d.fm.get("entities")
                if etype not in self.entity_types:
                    self.issue("ERROR", "E010", path, f"unknown entity_type '{etype}'")
                    continue
                if not isinstance(entries, list):
                    self.issue("ERROR", "E012", path, "registry must contain an 'entities' list")
                    continue
                for entry in entries:
                    if isinstance(entry, dict):
                        self._register_id(entry.get("id"), etype, entry, path)
                        if isinstance(entry.get("id"), str):
                            self.entities[entry["id"]] = entry
                    else:
                        self.issue("ERROR", "E013", path, "registry entry is not a mapping")
            elif d.kind == "note":
                self._register_id(d.fm.get("id"), str(d.fm.get("type")), d.fm, path)
            elif d.kind == "source":
                self._register_id(d.fm.get("id"), "source", d.fm, path)
            elif d.kind == "task":
                self._register_id(d.fm.get("id"), "task", d.fm, path)

    # ---- queries --------------------------------------------------------
    def notes(self) -> list[Doc]:
        return [d for d in self.docs if d.kind == "note" and d.fm is not None]

    def docs_of(self, kind: str) -> list[Doc]:
        return [d for d in self.docs if d.kind == kind and d.fm is not None]

    def type_of(self, ident: str) -> str | None:
        return self.ids[ident][0] if ident in self.ids else None

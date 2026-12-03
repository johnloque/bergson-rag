#!/usr/bin/env -S uv run --quiet --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml"]
# ///
"""Validate the brain/ memory against SCHEMA.md.

Usage: check.py [--brain DIR] [--level fast|full|deep] [--files F ...] [--today YYYY-MM-DD] [--json]

Levels
  fast  per-file schema and reference checks (use after each write; --files restricts the report)
  full  fast + logical consistency + orphan/size warnings + generated files up to date (before commit)
  deep  full + staleness warnings + contradiction candidates for semantic review (maintenance)

Exit code 1 when at least one ERROR is reported. Candidates (CAND) are for the agent to read and judge.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate  # noqa: E402
from brain_lib import ID_RE, JOURNAL_RE, Brain, Issue, find_brain, to_date  # noqa: E402

POSITIVE = {"stack_item": {"selected"}, "brick": {"operational"}}
DEAD = {"retired", "rejected", "dropped"}
LEVEL_ORDER = {"ERROR": 0, "WARN": 1, "CAND": 2}


class Checker:
    def __init__(self, brain: Brain, today: dt.date | None = None):
        self.b = brain
        self.s = brain.schema
        self.today = today or dt.date.today()
        self.issues: list[Issue] = list(brain.issues)
        self.limits = self.s.get("limits", {})

    # ---- helpers ----------------------------------------------------------
    def err(self, code: str, path: str, msg: str) -> None:
        self.issues.append(Issue("ERROR", code, path, msg))

    def warn(self, code: str, path: str, msg: str) -> None:
        self.issues.append(Issue("WARN", code, path, msg))

    def matches(self, ident: str, targets: list[str]) -> bool:
        if "any" in targets:
            return True
        if ident == "project":
            return "project" in targets
        t = self.b.type_of(ident)
        return t is not None and (t in targets or self.b.category(t) in targets)

    @staticmethod
    def is_required(spec: dict, fm: dict) -> bool:
        if spec.get("required"):
            return True
        rw = spec.get("required_when")
        if rw:
            return any(fm.get(k) in vals for k, vals in rw.items())
        return False

    def check_value(self, path: str, name: str, spec: dict, val, required: bool) -> None:
        kind = spec.get("kind", "str")
        if kind == "id":
            if not (isinstance(val, str) and ID_RE.match(val)):
                self.err("E013", path, f"'{name}' must be a lowercase ascii id (a-z, 0-9, '-')")
        elif kind == "str":
            if not isinstance(val, str):
                self.err("E013", path, f"'{name}' must be a string")
            else:
                lim = self.limits.get(spec.get("max_key", ""))
                if lim and len(val) > lim:
                    self.err("E015", path, f"'{name}' is {len(val)} characters, limit {lim}")
        elif kind == "date":
            if to_date(val) is None:
                self.err("E013", path, f"'{name}' must be a date YYYY-MM-DD")
        elif kind == "bool":
            if not isinstance(val, bool):
                self.err("E013", path, f"'{name}' must be true or false")
        elif kind == "enum":
            if val not in spec["values"]:
                self.err("E013", path, f"'{name}' must be one of {spec['values']} (got {val!r})")
        elif kind == "list":
            if not (isinstance(val, list) and all(isinstance(x, str) for x in val)):
                self.err("E013", path, f"'{name}' must be a list of strings")
        elif kind == "refs":
            if not (isinstance(val, list) and all(isinstance(x, str) for x in val)):
                self.err("E013", path, f"'{name}' must be a list of ids")
                return
            if spec.get("max") and len(val) > spec["max"]:
                self.err("E013", path, f"'{name}' accepts at most {spec['max']} id(s)")
            if required and spec.get("min") and len(val) < spec["min"]:
                self.err("E012", path, f"'{name}' needs at least {spec['min']} id(s)")
            targets = spec.get("targets", ["any"])
            for ref in val:
                if ref not in self.b.ids and ref != "project":
                    self.err("E020", path, f"'{name}' references unknown id '{ref}'")
                elif not self.matches(ref, targets):
                    kind_of = "project" if ref == "project" else self.b.type_of(ref)
                    self.err(
                        "E020",
                        path,
                        f"'{name}' references '{ref}' which is a {kind_of}; allowed: {targets}",
                    )

    def check_fields(self, path: str, fm: dict, fields: dict) -> None:
        for name, spec in fields.items():
            present = name in fm and fm[name] is not None and fm[name] != ""
            required = self.is_required(spec, fm)
            if required and not present:
                self.err("E012", path, f"missing required field '{name}'")
                continue
            if present:
                self.check_value(path, name, spec, fm[name], required)
        for key in fm:
            if key not in fields:
                self.err("E014", path, f"unknown field '{key}'")

    def check_entities_subset(self, path: str, fm: dict, fields: dict) -> None:
        ents = fm.get("entities") if isinstance(fm.get("entities"), list) else []
        for name, spec in fields.items():
            if name in ("entities", "sources") or spec.get("kind") != "refs":
                continue
            val = fm.get(name)
            if not isinstance(val, list):
                continue
            for ref in val:
                t = self.b.type_of(ref) if isinstance(ref, str) else None
                if t and self.b.category(t) == "entity" and ref not in ents:
                    self.err(
                        "E021", path, f"'{ref}' is used in '{name}' but missing from 'entities'"
                    )

    def check_identity(
        self, path: str, rel: Path, fm: dict, prefix: str, expected_type: str | None = None
    ) -> None:
        ident = fm.get("id")
        if isinstance(ident, str):
            if not ident.startswith(prefix + "-"):
                self.err("E010", path, f"id '{ident}' must start with '{prefix}-'")
            if rel.stem != ident:
                self.err("E010", path, f"file name '{rel.stem}' must equal the id '{ident}'")
        if expected_type and fm.get("type") != expected_type:
            self.err("E010", path, f"type must be '{expected_type}'")

    # ---- per-file checks --------------------------------------------------
    def check_registries(self) -> None:
        common = self.s["common_entity"]
        for d in self.b.docs_of("registry"):
            fm, path = d.fm, d.relstr
            for key in fm:
                if key not in ("type", "entity_type", "entities"):
                    self.err("E014", path, f"unknown field '{key}'")
            if fm.get("type") != "registry":
                self.err("E010", path, "type must be 'registry'")
            etype = fm.get("entity_type")
            if etype not in self.b.entity_types:
                continue
            spec = self.b.entity_types[etype]
            if d.rel.stem != spec["registry"]:
                self.err(
                    "E010", path, f"registry for '{etype}' must be named '{spec['registry']}.md'"
                )
            fields = {**common, **spec.get("fields", {})}
            for entry in fm.get("entities") or []:
                if not isinstance(entry, dict):
                    continue
                ident = entry.get("id")
                epath = f"{path}#{ident}"
                if isinstance(ident, str) and not ident.startswith(spec["id_prefix"] + "-"):
                    self.err("E010", epath, f"id '{ident}' must start with '{spec['id_prefix']}-'")
                if entry.get("status") not in spec["statuses"]:
                    self.err(
                        "E011",
                        epath,
                        f"status {entry.get('status')!r} not allowed; use one of {spec['statuses']}",
                    )
                self.check_fields(epath, entry, fields)

    def check_notes(self) -> None:
        common = self.s["common_note"]
        for d in self.b.notes():
            fm, path = d.fm, d.relstr
            ntype = fm.get("type")
            if ntype not in self.b.note_types:
                self.err(
                    "E010", path, f"unknown note type {ntype!r}; allowed: {list(self.b.note_types)}"
                )
                continue
            spec = self.b.note_types[ntype]
            fields = {**common, **spec.get("fields", {})}
            self.check_identity(path, d.rel, fm, spec["id_prefix"])
            if fm.get("status") not in spec["statuses"]:
                self.err(
                    "E011",
                    path,
                    f"status {fm.get('status')!r} not allowed for {ntype}; use one of {spec['statuses']}",
                )
            self.check_fields(path, fm, fields)
            self.check_entities_subset(path, fm, fields)
            sources = fm.get("sources")
            if isinstance(sources, list) and not sources and fm.get("verified") != "unchecked":
                self.err("E022", path, "no source: add 'sources' or set 'verified: unchecked'")
            lines = len(d.body.strip().splitlines())
            if lines > self.limits.get("note_body_max_lines", 10**9):
                self.warn(
                    "W050",
                    path,
                    f"body has {lines} lines (limit {self.limits['note_body_max_lines']}); split or tighten",
                )

    def check_sources(self) -> None:
        spec = self.s["source"]
        for d in self.b.docs_of("source"):
            self.check_identity(d.relstr, d.rel, d.fm, spec["id_prefix"], "source")
            self.check_fields(d.relstr, d.fm, spec["fields"])

    def check_tasks(self) -> None:
        spec = self.s["task"]
        for d in self.b.docs_of("task"):
            self.check_identity(d.relstr, d.rel, d.fm, spec["id_prefix"], "task")
            if d.fm.get("status") not in spec["statuses"]:
                self.err(
                    "E011",
                    d.relstr,
                    f"status {d.fm.get('status')!r} not allowed for task; use one of {spec['statuses']}",
                )
            self.check_fields(d.relstr, d.fm, spec["fields"])
            self.check_entities_subset(d.relstr, d.fm, spec["fields"])

    def check_journal(self) -> None:
        spec = self.s["journal"]["fields"]
        for d in self.b.docs_of("journal"):
            path = d.relstr
            m = JOURNAL_RE.match(path)
            if not m:
                self.err("E010", path, "journal files live at journal/YYYY/MM/YYYY-MM-DD.md")
            else:
                y, mo, y2, mo2, day = m.groups()
                if (y, mo) != (y2, mo2):
                    self.err("E010", path, "journal folder year/month must match the file name")
                if to_date(d.fm.get("date")) != to_date(f"{y2}-{mo2}-{day}"):
                    self.err("E010", path, "'date' must equal the date in the file name")
            if d.fm.get("type") != "journal":
                self.err("E010", path, "type must be 'journal'")
            self.check_fields(path, d.fm, spec)

    def check_special(self) -> None:
        for kind in ("project", "hot"):
            for d in self.b.docs_of(kind):
                if d.fm.get("type") != kind:
                    self.err("E010", d.relstr, f"type must be '{kind}'")
                self.check_fields(d.relstr, d.fm, self.s[kind]["fields"])
        for d in self.b.docs_of("hot"):
            lines = len(d.raw.splitlines())
            lim = self.limits.get("hot_max_lines")
            if lim and lines > lim:
                self.err(
                    "E015", d.relstr, f"HOT.md has {lines} lines, limit {lim}: rewrite it shorter"
                )

    # ---- cross-file consistency -------------------------------------------
    def find_cycle(self, graph: dict[str, list[str]]) -> list[str] | None:
        state: dict[str, int] = {}
        stack: list[str] = []

        def visit(n: str) -> list[str] | None:
            state[n] = 1
            stack.append(n)
            for m in graph.get(n, []):
                if state.get(m) == 1:
                    return stack[stack.index(m) :] + [m]
                if state.get(m) is None:
                    found = visit(m)
                    if found:
                        return found
            stack.pop()
            state[n] = 2
            return None

        for n in list(graph):
            if state.get(n) is None:
                found = visit(n)
                if found:
                    return found
        return None

    def _path(self, ident: str) -> str:
        return self.b.ids[ident][2] if ident in self.b.ids else "?"

    def consistency(self) -> None:
        b = self.b
        fm_of = lambda i: b.ids[i][1]  # noqa: E731
        notes = [d for d in b.notes() if isinstance(d.fm.get("id"), str)]

        # supersession
        superseders: dict[str, list[str]] = defaultdict(list)
        graph: dict[str, list[str]] = {}
        for d in notes:
            fm = d.fm
            sup = fm.get("supersedes")
            if not isinstance(sup, list):
                continue
            graph[fm["id"]] = [t for t in sup if t in b.ids]
            for t in sup:
                if t not in b.ids:
                    continue
                ttype = b.type_of(t)
                if ttype != fm.get("type"):
                    self.err(
                        "E030",
                        d.relstr,
                        f"'{fm['id']}' supersedes '{t}' which is a {ttype}, not a {fm.get('type')}",
                    )
                    continue
                superseders[t].append(fm["id"])
                want = "superseded" if ttype == "decision" else "retired"
                if fm_of(t).get("status") != want:
                    self.err(
                        "E030",
                        self._path(t),
                        f"'{t}' is superseded by '{fm['id']}' but its status is '{fm_of(t).get('status')}' (expected '{want}')",
                    )
        for d in notes:
            if (
                d.fm.get("type") == "decision"
                and d.fm.get("status") == "superseded"
                and not superseders[d.fm["id"]]
            ):
                self.err("E030", d.relstr, "status is 'superseded' but no decision supersedes it")
        cyc = self.find_cycle(graph)
        if cyc:
            self.err("E030", self._path(cyc[0]), "supersedes cycle: " + " -> ".join(cyc))

        # active decisions versus entity states
        for d in notes:
            fm = d.fm
            if (
                fm.get("type") == "decision"
                and fm.get("status") == "active"
                and isinstance(fm.get("rejects"), list)
            ):
                for r in fm["rejects"]:
                    if r in b.ids:
                        etype, entry = b.ids[r][0], b.ids[r][1]
                        if entry.get("status") in POSITIVE.get(etype, set()):
                            self.err(
                                "E031",
                                d.relstr,
                                f"active decision rejects '{r}' which is '{entry.get('status')}'; update one of them",
                            )
            if (
                fm.get("type") == "decision"
                and fm.get("status") == "active"
                and not fm.get("rejects")
                and not fm.get("rejected_options")
                and not fm.get("no_alternative")
            ):
                self.warn(
                    "W031",
                    d.relstr,
                    "active decision with no rejected alternative: add 'rejects', 'rejected_options' or 'no_alternative: true'",
                )
            if (
                fm.get("type") == "question"
                and fm.get("status") == "resolved"
                and isinstance(fm.get("resolved_by"), list)
            ):
                for r in fm["resolved_by"]:
                    if r in b.ids and fm_of(r).get("status") not in ("active", "superseded"):
                        self.err(
                            "E036",
                            d.relstr,
                            f"resolved by '{r}' whose status is '{fm_of(r).get('status')}'",
                        )
            if (
                fm.get("type") == "rule"
                and fm.get("status") == "active"
                and isinstance(fm.get("applies_to"), list)
            ):
                for r in fm["applies_to"]:
                    if r in b.entities and b.entities[r].get("status") in DEAD:
                        self.warn(
                            "W037",
                            d.relstr,
                            f"active rule applies to '{r}' which is '{b.entities[r].get('status')}'",
                        )

        # bricks versus their implementations
        for ident, entry in b.entities.items():
            if b.ids[ident][0] == "brick" and entry.get("status") == "operational":
                impl = entry.get("implemented_by") or []
                states = [b.entities.get(i, {}).get("status") for i in impl]
                if impl and all(s in ("rejected", "retired") for s in states):
                    self.err(
                        "E034",
                        self._path(ident),
                        f"operational brick '{ident}' is only implemented by rejected or retired stack items",
                    )
            if b.ids[ident][0] == "stack_item" and entry.get("status") == "selected":
                if not entry.get("version") or not entry.get("license"):
                    self.warn(
                        "W021",
                        self._path(ident),
                        f"selected stack item '{ident}' lacks version or license",
                    )

        # tasks and milestones
        tasks = {d.fm["id"]: d.fm for d in b.docs_of("task") if isinstance(d.fm.get("id"), str)}
        for tid, t in tasks.items():
            if t.get("status") == "done" and isinstance(t.get("depends_on"), list):
                for dep in t["depends_on"]:
                    if dep in tasks and tasks[dep].get("status") not in ("done", "dropped"):
                        self.err(
                            "E035",
                            self._path(tid),
                            f"task '{tid}' is done but depends on '{dep}' ({tasks[dep].get('status')})",
                        )
        cyc = self.find_cycle(
            {
                tid: [x for x in (t.get("depends_on") or []) if x in tasks]
                for tid, t in tasks.items()
            }
        )
        if cyc:
            self.err("E035", self._path(cyc[0]), "task dependency cycle: " + " -> ".join(cyc))
        ms = {i: e for i, e in b.entities.items() if b.ids[i][0] == "milestone"}
        for mid, m in ms.items():
            if m.get("status") == "reached":
                for tid, t in tasks.items():
                    tm = t.get("milestone")
                    tm = tm[0] if isinstance(tm, list) and tm else tm
                    if tm == mid and t.get("status") in ("todo", "doing"):
                        self.err(
                            "E035",
                            self._path(mid),
                            f"milestone '{mid}' is reached but task '{tid}' is {t.get('status')}",
                        )
                for dep in m.get("depends_on") or []:
                    if dep in ms and ms[dep].get("status") != "reached":
                        self.err(
                            "E035",
                            self._path(mid),
                            f"milestone '{mid}' is reached but depends on '{dep}' ({ms[dep].get('status')})",
                        )
        cyc = self.find_cycle(
            {mid: [x for x in (m.get("depends_on") or []) if x in ms] for mid, m in ms.items()}
        )
        if cyc:
            self.err("E035", self._path(cyc[0]), "milestone dependency cycle: " + " -> ".join(cyc))

        # orphans
        referenced: set[str] = set()
        for d in b.docs:
            if d.fm is None or d.kind not in ("note", "task", "source"):
                continue
            for key in ("entities", "milestone"):
                v = d.fm.get(key)
                if isinstance(v, list):
                    referenced.update(x for x in v if isinstance(x, str))
        for ident, entry in b.entities.items():
            has_out = False
            for k, v in entry.items():
                if k in ("id",) or not isinstance(v, list):
                    continue
                if v and all(isinstance(x, str) and x in b.ids for x in v):
                    has_out = True
                    referenced.update(v)
            if has_out:
                referenced.add(ident)
        for ident in b.entities:
            if ident not in referenced:
                self.warn("W020", self._path(ident), f"entity '{ident}' is never referenced")

    def generated(self) -> None:
        try:
            rendered = generate.render_all(self.b)
        except Exception as exc:  # noqa: BLE001
            self.err("E040", "INDEX.md", f"cannot render generated files: {exc}")
            return
        for name, text in rendered.items():
            p = self.b.root / name
            if not p.exists():
                self.err("E040", name, "missing generated file: run .hooks/generate.py")
            elif p.read_text(encoding="utf-8") != text:
                self.err("E040", name, "stale generated file: run .hooks/generate.py")

    # ---- deep ---------------------------------------------------------------
    def staleness(self) -> None:
        cfg = self.s.get("staleness_days", {})
        rules = [
            ("decision", "proposed", "decision_proposed"),
            ("question", "open", "question_open"),
            ("limitation", "open", "limitation_open"),
        ]
        for d in self.b.notes():
            for ntype, status, key in rules:
                if d.fm.get("type") == ntype and d.fm.get("status") == status and key in cfg:
                    upd = to_date(d.fm.get("updated"))
                    if upd and (self.today - upd).days > cfg[key]:
                        self.warn(
                            "W010",
                            d.relstr,
                            f"{ntype} still '{status}' for {(self.today - upd).days} days (limit {cfg[key]}): decide, update or close it",
                        )

    def candidates(self) -> None:
        need = self.s.get("candidates", {}).get("min_shared_entities", 2)
        active = [
            d
            for d in self.b.notes()
            if d.fm.get("type") in ("decision", "rule")
            and d.fm.get("status") == "active"
            and isinstance(d.fm.get("id"), str)
            and isinstance(d.fm.get("entities"), list)
        ]
        active.sort(key=lambda d: d.fm["id"])
        for i, a in enumerate(active):
            for c in active[i + 1 :]:
                shared = set(a.fm["entities"]) & set(c.fm["entities"])
                linked = c.fm["id"] in (a.fm.get("supersedes") or []) or a.fm["id"] in (
                    c.fm.get("supersedes") or []
                )
                if len(shared) >= need and not linked:
                    self.issues.append(
                        Issue(
                            "CAND",
                            "C001",
                            a.relstr,
                            f"read together with {c.fm['id']} ({c.relstr}): both active, share {', '.join(sorted(shared))}; check they do not contradict each other",
                        )
                    )

    # ---- driver -------------------------------------------------------------
    def run(self, level: str) -> list[Issue]:
        self.check_registries()
        self.check_notes()
        self.check_sources()
        self.check_tasks()
        self.check_journal()
        self.check_special()
        if level in ("full", "deep"):
            self.consistency()
            self.generated()
        if level == "deep":
            self.staleness()
            self.candidates()
        return self.issues


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--brain")
    ap.add_argument("--level", choices=["fast", "full", "deep"], default="full")
    ap.add_argument("--files", nargs="*")
    ap.add_argument("--today")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    root = find_brain(args.brain)
    today = to_date(args.today) if args.today else None
    issues = Checker(Brain(root), today).run(args.level)
    if args.files:
        wanted = set()
        for f in args.files:
            p = Path(f)
            p = p if p.is_absolute() else Path.cwd() / p
            try:
                wanted.add(p.resolve().relative_to(root).as_posix())
            except ValueError:
                wanted.add(Path(f).as_posix())
        issues = [i for i in issues if i.path.split("#")[0] in wanted]
    issues.sort(key=lambda i: (i.path, LEVEL_ORDER[i.level], i.code, i.msg))
    if args.json:
        print(json.dumps([i.__dict__ for i in issues], indent=2))
    else:
        for i in issues:
            print(i)
        n = {k: sum(1 for i in issues if i.level == k) for k in LEVEL_ORDER}
        print(
            f"{n['ERROR']} error(s), {n['WARN']} warning(s), {n['CAND']} candidate(s) [{args.level}]"
        )
    return 1 if any(i.level == "ERROR" for i in issues) else 0


if __name__ == "__main__":
    sys.exit(main())

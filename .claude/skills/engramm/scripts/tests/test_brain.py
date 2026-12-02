#!/usr/bin/env python3
"""Tests for the engramm scripts. Run: uv run --with pyyaml python -m unittest discover -s scripts/tests -v"""

import contextlib
import datetime as dt
import io
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stdout
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SCRIPTS))

import check  # noqa: E402
import find  # noqa: E402
import generate  # noqa: E402
import import_memory  # noqa: E402
import init_brain  # noqa: E402
import new  # noqa: E402
import reorg  # noqa: E402
from brain_lib import Brain, dump_document, split_frontmatter  # noqa: E402

D = dt.date(2026, 12, 1)


def patch_note(root: Path, ident: str, **upd):
    path = next(root.rglob(f"{ident}.md"))
    fm, body = split_frontmatter(path.read_text(encoding="utf-8"))
    fm.update(upd)
    path.write_text(dump_document(fm, body), encoding="utf-8")


def patch_entity(root: Path, ident: str, **upd):
    for path in (root / "wiki" / "registries").glob("*.md"):
        fm, body = split_frontmatter(path.read_text(encoding="utf-8"))
        for e in fm["entities"]:
            if e["id"] == ident:
                e.update(upd)
                path.write_text(dump_document(fm, body), encoding="utf-8")
                return
    raise KeyError(ident)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.proj = Path(self.tmp.name)
        with redirect_stdout(io.StringIO()):
            init_brain.main(
                [str(self.proj), "--name", "Demo", "--goal", "Test memory", "--date", "2026-12-01"]
            )
        self.root = self.proj / "brain"

    def tearDown(self):
        self.tmp.cleanup()

    def issues(self, level="full", today=D):
        return check.Checker(Brain(self.root), today).run(level)

    def regen(self):
        for name, text in generate.render_all(Brain(self.root)).items():
            (self.root / name).write_text(text, encoding="utf-8")

    def codes(self, level="full", kind="ERROR", today=D):
        return sorted(i.code for i in self.issues(level, today) if i.level == kind)

    def build_valid(self):
        r = self.root
        self.brick = new.create_entity(
            r, "brick", "Semantic search", "Dense retrieval over passages"
        )
        self.qdrant = new.create_entity(r, "stack_item", "Qdrant", "Vector store")
        self.ladybug = new.create_entity(r, "stack_item", "LadybugDB", "Embedded graph database")
        self.ms = new.create_entity(r, "milestone", "Step 0", "Plug an agent on the retrieval")
        patch_entity(
            r, self.qdrant, nature="tool", version="1.12", license="Apache-2.0", status="selected"
        )
        patch_entity(r, self.ladybug, nature="tool", status="candidate")
        patch_entity(r, self.brick, implemented_by=[self.qdrant], status="operational")
        patch_entity(r, self.ms, success_criterion="Two clients call search", delivers=[self.brick])
        src = new.create_source(
            r,
            "Audit report",
            "Audit of the current code base",
            "internal",
            "report",
            "docs/audit/01-audit.md",
            [self.brick],
            D,
        ).stem
        self.src = src
        dec = new.create_note(
            r,
            "decision",
            "Keep Qdrant as store",
            "Qdrant stays the reference store until the spike says otherwise",
            entities=[self.brick, self.qdrant, self.ladybug],
            sources=[src],
            today=D,
        ).stem
        patch_note(
            r,
            dec,
            status="active",
            decided_on=D,
            verified="checked",
            verified_on=D,
            rejects=[self.ladybug],
        )
        self.dec = dec
        exp = new.create_note(
            r,
            "experiment",
            "Spike store",
            "Compare the store candidates on filtered search",
            entities=[self.qdrant],
            sources=[src],
            today=D,
        ).stem
        patch_note(
            r,
            exp,
            status="done",
            tests=[self.qdrant],
            verdict="Qdrant is enough",
            decides=[dec],
            verified="checked",
            verified_on=D,
        )
        self.exp = exp
        lim = new.create_note(
            r,
            "limitation",
            "Reranker is slow",
            "Reranking 15 candidates takes 8 seconds",
            entities=[self.qdrant],
            sources=[src],
            today=D,
        ).stem
        patch_note(
            r,
            lim,
            affects=[self.qdrant],
            severity="medium",
            origin="observed",
            verified="checked",
            verified_on=D,
        )
        self.lim = lim
        q = new.create_note(
            r,
            "question",
            "French FTS",
            "Is French full text search good enough?",
            entities=[self.ladybug],
            sources=[],
            today=D,
        ).stem
        patch_note(r, q, about=[self.ladybug])
        self.q = q
        rule = new.create_note(
            r,
            "rule",
            "Frozen ids",
            "Paragraph ids are never renumbered",
            entities=[self.brick],
            sources=[src],
            today=D,
        ).stem
        patch_note(
            r,
            rule,
            status="active",
            severity="mandatory",
            verification="index twice and compare ids",
            applies_to=[self.brick],
            derives_from=[dec],
            verified="checked",
            verified_on=D,
        )
        self.rule = rule
        task = new.create_task(
            r,
            "Expose search over MCP",
            "Wrap search in an MCP server",
            "p1",
            self.ms,
            [self.brick],
            D,
        ).stem
        self.task = task
        self.regen()


class TestHappyPath(Base):
    def test_init_is_clean(self):
        self.assertEqual(self.codes(), [])

    def test_init_leaves_hot_current(self):
        from brain_lib import changed_since_hot

        self.assertEqual(changed_since_hot(self.root), [])

    def test_valid_memory_has_no_errors(self):
        self.build_valid()
        errs = [str(i) for i in self.issues() if i.level == "ERROR"]
        self.assertEqual(errs, [])

    def test_generated_files(self):
        self.build_valid()
        index = (self.root / "INDEX.md").read_text()
        self.assertIn(self.dec, index)
        self.assertIn("brick-semantic-search", index)
        self.assertIn(self.task, (self.root / "BACKLOG.md").read_text())
        self.assertIn(
            "Success criterion: Two clients call search", (self.root / "ROADMAP.md").read_text()
        )
        self.assertEqual(generate.main(["--brain", str(self.root), "--check"]), 0)

    def test_generation_is_deterministic(self):
        self.build_valid()
        a = generate.render_all(Brain(self.root))
        b = generate.render_all(Brain(self.root))
        self.assertEqual(a, b)

    def test_journal_append(self):
        self.build_valid()
        new.append_journal(self.root, "Added a decision", [self.dec], D)
        new.append_journal(self.root, "Added a rule", [self.rule, self.dec], D)
        j = next((self.root / "journal").rglob("2026-12-01.md"))
        fm, body = split_frontmatter(j.read_text())
        self.assertEqual(fm["touched"], sorted([self.dec, self.rule]))
        self.assertIn("- Added a decision", body)
        self.assertIn("- Added a rule", body)
        self.assertEqual(self.codes(), [])
        new.append_journal(self.root, "Next day", [], dt.date(2026, 12, 2))
        self.assertEqual(self.codes(), [])

    def test_cli_regenerates_generated_files(self):
        self.build_valid()
        with redirect_stdout(io.StringIO()):
            new.main(
                [
                    "--brain",
                    str(self.root),
                    "task",
                    "--title",
                    "Cli task",
                    "--summary",
                    "Made from the command line",
                    "--entities",
                    self.brick,
                ]
            )
            new.main(
                [
                    "--brain",
                    str(self.root),
                    "entity",
                    "concept",
                    "--name",
                    "Duree",
                    "--summary",
                    "Lived time",
                ]
            )
        self.assertIn("task-cli-task", (self.root / "BACKLOG.md").read_text())
        self.assertIn("concept-duree", (self.root / "INDEX.md").read_text())
        self.assertNotIn("E040", self.codes())

    def test_cli_rejects_bad_enums_and_ids(self):
        self.build_valid()
        bad = [
            ["task", "--title", "x", "--summary", "y", "--priority", "p9"],
            [
                "source",
                "--title",
                "x",
                "--summary",
                "y",
                "--origin",
                "foo",
                "--kind",
                "report",
                "--access",
                "a",
            ],
            ["note", "verdict", "--title", "x", "--summary", "y"],
            ["note", "question", "--title", "x", "--summary", "y", "--entities", "brick-nope"],
            ["note", "question", "--title", "x", "--summary", "y", "--sources", self.brick],
            ["task", "--title", "x", "--summary", "y", "--milestone", self.brick],
        ]
        before = sorted(p.relative_to(self.root) for p in self.root.rglob("*.md"))
        for argv in bad:
            with (
                self.assertRaises(SystemExit, msg=argv),
                redirect_stdout(io.StringIO()),
                contextlib.redirect_stderr(io.StringIO()),
            ):
                new.main(["--brain", str(self.root), *argv])
        self.assertEqual(sorted(p.relative_to(self.root) for p in self.root.rglob("*.md")), before)

    def test_unique_ids(self):
        r = self.root
        a = new.create_note(r, "question", "Same title", "one", today=D).stem
        b = new.create_note(r, "question", "Same title", "two", today=D).stem
        self.assertNotEqual(a, b)


class TestErrors(Base):
    def setUp(self):
        super().setUp()
        self.build_valid()

    def test_unknown_reference(self):
        patch_note(
            self.root, self.dec, entities=[self.brick, "brick-nope", self.qdrant, self.ladybug]
        )
        self.assertIn("E020", self.codes())

    def test_wrong_target_type(self):
        patch_note(self.root, self.lim, affects=[self.ms])
        self.assertIn("E020", self.codes())

    def test_bad_status(self):
        patch_note(self.root, self.q, status="maybe")
        self.assertIn("E011", self.codes())

    def test_missing_source_needs_verified_no(self):
        patch_note(self.root, self.lim, sources=[], verified="checked", verified_on=D)
        self.assertIn("E022", self.codes())
        patch_note(self.root, self.lim, verified="unchecked")
        self.assertNotIn("E022", self.codes())

    def test_rule_needs_verification(self):
        patch_note(self.root, self.rule, verification="")
        self.assertIn("E012", self.codes())

    def test_unknown_field(self):
        patch_note(self.root, self.q, colour="red")
        self.assertIn("E014", self.codes())

    def test_summary_too_long(self):
        patch_note(self.root, self.q, summary="x" * 200)
        self.assertIn("E015", self.codes())

    def test_typed_ref_must_be_in_entities(self):
        patch_note(self.root, self.lim, entities=[])
        self.assertIn("E021", self.codes())

    def test_file_name_must_match_id(self):
        path = next(self.root.rglob(f"{self.q}.md"))
        path.rename(path.with_name("q-other.md"))
        self.assertIn("E010", self.codes())

    def test_rejected_options_count_as_alternatives(self):
        patch_note(
            self.root, self.dec, rejects=[], entities=[self.brick, self.qdrant, self.ladybug]
        )
        self.assertTrue(any(i.code == "W031" for i in self.issues()))
        patch_note(self.root, self.dec, rejected_options=["extend the calibration set"])
        self.assertFalse(any(i.code == "W031" for i in self.issues()))

    def test_agent_memory_source_kind(self):
        new.create_source(
            self.root,
            "Auto-memory import",
            "Imported entries",
            "internal",
            "agent_memory",
            "~/.claude/projects/x/memory",
            [],
            D,
        )
        self.regen()
        self.assertEqual(self.codes(), [])

    def test_supersession_consistency(self):
        new_dec = new.create_note(
            self.root,
            "decision",
            "Switch store",
            "Move to another store",
            entities=[self.qdrant],
            sources=[self.src],
            today=D,
        ).stem
        patch_note(
            self.root,
            new_dec,
            status="active",
            decided_on=D,
            no_alternative=True,
            supersedes=[self.dec],
            verified="unchecked",
        )
        self.assertIn("E030", self.codes())  # old decision still active
        patch_note(self.root, self.dec, status="superseded")
        self.regen()
        self.assertNotIn("E030", self.codes())

    def test_superseded_without_superseder(self):
        patch_note(self.root, self.dec, status="superseded")
        self.assertIn("E030", self.codes())

    def test_active_decision_rejecting_selected_item(self):
        patch_note(self.root, self.dec, rejects=[self.qdrant])
        self.assertIn("E031", self.codes())

    def test_operational_brick_with_dead_implementation(self):
        patch_entity(self.root, self.qdrant, status="rejected")
        self.assertIn("E034", self.codes())

    def test_done_task_with_open_dependency(self):
        t2 = new.create_task(
            self.root, "Second task", "Depends on the first", "p2", None, [self.brick], D
        ).stem
        patch_note(self.root, self.task, depends_on=[t2], status="done", done_on=D)
        self.regen()
        self.assertIn("E035", self.codes())

    def test_reached_milestone_with_open_task(self):
        patch_entity(self.root, self.ms, status="reached")
        self.regen()
        self.assertIn("E035", self.codes())

    def test_resolved_question_needs_decision(self):
        patch_note(self.root, self.q, status="resolved")
        self.assertIn("E012", self.codes())
        patch_note(self.root, self.q, resolved_by=[self.dec])
        self.assertNotIn("E012", self.codes())

    def test_done_experiment_needs_decides(self):
        patch_note(self.root, self.exp, decides=[])
        self.assertIn("E012", self.codes())

    def test_stale_generated_file(self):
        (self.root / "INDEX.md").write_text("tampered\n")
        self.assertIn("E040", self.codes("full"))
        self.assertNotIn("E040", self.codes("fast"))

    def test_hot_too_long(self):
        (self.root / "HOT.md").write_text(
            dump_document({"type": "hot", "updated": D}, "\n" + "line\n" * 80)
        )
        self.assertIn("E015", self.codes())

    def test_journal_date_mismatch(self):
        j = next((self.root / "journal").rglob("2026-12-01.md"))
        fm, body = split_frontmatter(j.read_text())
        fm["date"] = dt.date(2026, 12, 2)
        j.write_text(dump_document(fm, body))
        self.assertIn("E010", self.codes())


class TestDeep(Base):
    def setUp(self):
        super().setUp()
        self.build_valid()

    def test_contradiction_candidates(self):
        other = new.create_note(
            self.root,
            "decision",
            "Use graph store",
            "Use an embedded graph database instead",
            entities=[self.qdrant, self.ladybug, self.brick],
            sources=[self.src],
            today=D,
        ).stem
        patch_note(
            self.root,
            other,
            status="active",
            decided_on=D,
            no_alternative=True,
            verified="unchecked",
        )
        self.regen()
        cands = [i for i in self.issues("deep") if i.level == "CAND"]
        self.assertTrue(any(other in i.msg or other in i.path for i in cands))
        self.assertEqual([i for i in self.issues("full") if i.level == "CAND"], [])

    def test_staleness(self):
        patch_note(self.root, self.q, updated=dt.date(2026, 6, 1))
        warns = [i for i in self.issues("deep", dt.date(2026, 12, 1)) if i.code == "W010"]
        self.assertEqual(len(warns), 1)

    def test_orphan_entity_warning(self):
        orphan = new.create_entity(self.root, "concept", "Lonely concept", "Nobody mentions it")
        self.regen()
        self.assertTrue(any(i.code == "W020" and orphan in i.msg for i in self.issues("full")))


class TestReorg(Base):
    def setUp(self):
        super().setUp()
        self.build_valid()

    def test_suggest_apply_and_check(self):
        ids = []
        for n in range(5):
            ident = new.create_note(
                self.root,
                "question",
                f"Retrieval question {n}",
                "A question about retrieval",
                entities=[self.brick],
                sources=[],
                today=D,
            ).stem
            patch_note(self.root, ident, about=[self.brick])
            ids.append(ident)
        self.regen()
        buf = io.StringIO()
        with redirect_stdout(buf):
            reorg.suggest(Brain(self.root))
        self.assertIn(self.brick, buf.getvalue())
        plan = self.root / "plan.yaml"
        plan.write_text(
            "moves:\n" + "".join(f"  - {{id: {i}, to: retrieval/dense}}\n" for i in ids)
        )
        with redirect_stdout(io.StringIO()):
            self.assertEqual(reorg.apply(Brain(self.root), plan, False), 0)
        self.assertTrue((self.root / "wiki" / f"{ids[0]}.md").exists())
        with redirect_stdout(io.StringIO()):
            self.assertEqual(reorg.apply(Brain(self.root), plan, True), 0)
        self.assertTrue((self.root / "wiki" / "retrieval" / "dense" / f"{ids[0]}.md").exists())
        self.assertFalse((self.root / "wiki" / f"{ids[0]}.md").exists())
        self.assertEqual(self.codes(), [])
        self.assertIn("### retrieval/dense/", (self.root / "INDEX.md").read_text())

    def test_plan_rejects_unsafe_moves(self):
        plan = self.root / "plan.yaml"
        for bad in ("../outside", "registries", "/abs", ".hidden"):
            plan.write_text(f"moves:\n  - {{id: {self.q}, to: {bad}}}\n")
            with redirect_stdout(io.StringIO()):
                self.assertEqual(reorg.apply(Brain(self.root), plan, True), 1, bad)
        plan.write_text(f"moves:\n  - {{id: {self.brick}, to: x}}\n")
        with redirect_stdout(io.StringIO()):
            self.assertEqual(reorg.apply(Brain(self.root), plan, True), 1)


class TestHooks(Base):
    def setUp(self):
        super().setUp()
        self.build_valid()

    def run_hook(self, script, payload):
        return subprocess.run(
            [sys.executable, str(self.root / ".hooks" / script)],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
        )

    def test_post_write_ok_and_refresh(self):
        new_q = new.create_note(
            self.root,
            "question",
            "Hook question",
            "Created before the hook runs",
            entities=[self.ladybug],
            sources=[],
            today=D,
        )
        patch_note(self.root, new_q.stem, about=[self.ladybug])
        r = self.run_hook("claude_post_write.py", {"tool_input": {"file_path": str(new_q)}})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(new_q.stem, (self.root / "INDEX.md").read_text())

    def test_post_write_reports_errors(self):
        patch_note(self.root, self.q, status="maybe")
        path = next(self.root.rglob(f"{self.q}.md"))
        r = self.run_hook("claude_post_write.py", {"tool_input": {"file_path": str(path)}})
        self.assertEqual(r.returncode, 2)
        self.assertIn("E011", r.stderr)

    def test_post_write_ignores_other_files(self):
        r = self.run_hook(
            "claude_post_write.py", {"tool_input": {"file_path": "/tmp/elsewhere.md"}}
        )
        self.assertEqual(r.returncode, 0)

    def test_post_write_protects_generated_files(self):
        r = self.run_hook(
            "claude_post_write.py", {"tool_input": {"file_path": str(self.root / "INDEX.md")}}
        )
        self.assertEqual(r.returncode, 2)

    def age_hot(self):
        old = time.time() - 1000
        os.utime(self.root / "HOT.md", (old, old))

    def touch(self, n):
        files = sorted(p for p in (self.root / "wiki").rglob("*.md"))[:n]
        for p in files:
            os.utime(p, None)
        return files

    def test_stop_hook_waits_for_enough_changes(self):
        hot = self.root / "HOT.md"
        hot.write_text(hot.read_text())  # HOT newer than everything
        time.sleep(0.01)
        self.touch(2)
        r = self.run_hook("claude_stop_hot.py", {})
        self.assertEqual(r.stdout.strip(), "")

    def test_stop_hook_blocks_once(self):
        self.age_hot()
        r = self.run_hook("claude_stop_hot.py", {})
        self.assertEqual(json.loads(r.stdout)["decision"], "block")
        r = self.run_hook("claude_stop_hot.py", {"stop_hook_active": True})
        self.assertEqual(r.stdout.strip(), "")
        hot = self.root / "HOT.md"
        hot.write_text(hot.read_text())  # rewriting HOT.md makes it newer
        r = self.run_hook("claude_stop_hot.py", {})
        self.assertEqual(r.stdout.strip(), "")

    def test_session_start_reports_stale_hot(self):
        hot = self.root / "HOT.md"
        hot.write_text(hot.read_text())
        r = self.run_hook("claude_session_start.py", {})
        self.assertEqual(r.stdout.strip(), "")
        time.sleep(0.01)
        self.touch(1)
        r = self.run_hook("claude_session_start.py", {})
        self.assertIn("HOT.md is older than 1 memory change", r.stdout)

    def test_git_pre_commit_hook_blocks_bad_memory(self):
        subprocess.run(["git", "init", "-q", str(self.proj)], check=True)
        hook = init_brain.git_hook_script("brain")
        hook_path = self.proj / ".git" / "hooks" / "pre-commit"
        hook_path.parent.mkdir(exist_ok=True)
        hook_path.write_text(hook)
        hook_path.chmod(0o755)
        self.assertEqual(
            subprocess.run(["sh", str(hook_path)], cwd=self.proj, capture_output=True).returncode, 0
        )
        patch_note(self.root, self.q, status="maybe")
        self.assertEqual(
            subprocess.run(["sh", str(hook_path)], cwd=self.proj, capture_output=True).returncode, 1
        )

    def test_git_pre_commit_hook_skips_without_yaml(self):
        subprocess.run(["git", "init", "-q", str(self.proj)], check=True)
        hook_path = self.proj / ".git" / "hooks" / "pre-commit"
        hook_path.parent.mkdir(exist_ok=True)
        hook_path.write_text(init_brain.git_hook_script("brain"))
        patch_note(self.root, self.q, status="maybe")
        bare = self.proj / "bin"  # a PATH with git and a python3 that has no yaml, and no uv
        bare.mkdir()
        (bare / "python3").write_text("#!/bin/sh\nexit 1\n")
        (bare / "python3").chmod(0o755)
        os.symlink(
            subprocess.run(["which", "git"], capture_output=True, text=True).stdout.strip(),
            bare / "git",
        )
        env = {**os.environ, "PATH": f"{bare}:/usr/bin:/bin"}
        if (
            subprocess.run(["sh", "-c", "command -v uv"], env=env, capture_output=True).returncode
            == 0
        ):
            self.skipTest("uv is on the system PATH")
        r = subprocess.run(
            ["sh", str(hook_path)], cwd=self.proj, env=env, capture_output=True, text=True
        )
        self.assertEqual(r.returncode, 0)
        self.assertIn("brain check skipped", r.stderr)


class TestUpgrade(Base):
    def test_upgrade_restores_scripts_and_keeps_notes(self):
        hooks = self.root / ".hooks"
        (hooks / "check.py").write_text("# stale copy\n")
        (hooks / "old_tool.py").write_text("# no longer shipped\n")
        agents = self.root / "AGENTS.md"
        agents.write_text(agents.read_text() + "\nLocal rule.\n")
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = init_brain.main([str(self.proj), "--upgrade-hooks"])
        self.assertEqual(rc, 0, buf.getvalue())
        self.assertEqual((hooks / "check.py").read_text(), (SCRIPTS / "check.py").read_text())
        self.assertTrue((hooks / "claude_session_start.py").exists())
        self.assertIn("old_tool.py", buf.getvalue())
        self.assertIn("AGENTS.md differs", buf.getvalue())
        self.assertIn("Local rule.", agents.read_text())
        self.assertIn("SessionStart", (hooks / "claude-settings.example.json").read_text())

    def test_upgrade_needs_a_brain(self):
        with tempfile.TemporaryDirectory() as other, redirect_stdout(io.StringIO()):
            self.assertEqual(init_brain.main([other, "--upgrade-hooks"]), 1)

    def test_init_still_requires_name_and_goal(self):
        with (
            tempfile.TemporaryDirectory() as other,
            self.assertRaises(SystemExit),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            init_brain.main([other])


class TestFind(Base):
    def setUp(self):
        super().setUp()
        self.build_valid()

    def ids(self, *words, **kw):
        return [it["id"] for it in find.search(Brain(self.root), words, **kw)]

    def test_words_match_id_title_summary_ignoring_case_and_accents(self):
        patch_note(self.root, self.q, summary="Is French full text search good enough? Durée")
        self.assertEqual(self.ids("french", "DUREE"), [self.q])
        self.assertIn(self.qdrant, self.ids("vector"))
        self.assertEqual(self.ids("nothing-like-this"), [])

    def test_body_only_with_flag(self):
        path = next(self.root.rglob(f"{self.rule}.md"))
        path.write_text(path.read_text() + "Checked with a reindex of the corpus.\n")
        self.assertEqual(self.ids("reindex"), [])
        self.assertEqual(self.ids("reindex", body=True), [self.rule])

    def test_type_status_ref_folder_filters(self):
        self.assertEqual(self.ids(types=["decision"]), [self.dec])
        self.assertEqual(
            sorted(self.ids(types=["note"], statuses=["active"])), sorted([self.dec, self.rule])
        )
        self.assertIn(self.ms, self.ids(types=["entity"]))
        linked = self.ids(ref=self.dec)
        self.assertEqual(sorted(linked), sorted([self.dec, self.exp, self.rule]))
        self.assertIn(self.task, self.ids(ref=self.ms))
        self.assertEqual(self.ids(folder="retrieval"), [])

    def test_cli_output_and_limit(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(find.main(["--brain", str(self.root), "--limit", "1"]), 0)
        lines = buf.getvalue().strip().splitlines()
        self.assertEqual(len(lines), 2)
        self.assertIn("not shown", lines[-1])


class TestImportMemory(unittest.TestCase):
    def test_lists_entries_with_routes(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / "MEMORY.md").write_text("- [A](a.md) — index\n")
            (d / "a.md").write_text(
                "---\nname: a\ndescription: a project fact\nmetadata:\n  type: project\n---\nSee [[b]].\n"
            )
            (d / "b.md").write_text(
                "---\nname: b\ndescription: how the user likes it\ntype: user\n---\nBody\n"
            )
            (d / "c.md").write_text("no front matter\n")
            found = {e["file"]: e for e in import_memory.entries(d)}
            self.assertEqual(set(found), {"a.md", "b.md", "c.md"})
            self.assertEqual((found["a.md"]["route"], found["a.md"]["links"]), ("import", ["b"]))
            self.assertEqual(found["b.md"]["route"], "keep")
            self.assertEqual(found["c.md"]["route"], "review")

    def test_memory_dir_slug(self):
        self.assertTrue(
            str(import_memory.memory_dir(Path("/Users/x/Dev/bergson-rag"))).endswith(
                ".claude/projects/-Users-x-Dev-bergson-rag/memory"
            )
        )


if __name__ == "__main__":
    unittest.main()

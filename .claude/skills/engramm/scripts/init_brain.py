#!/usr/bin/env -S uv run --quiet --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml"]
# ///
"""Create an empty brain/ memory in a project, or upgrade the scripts of an existing one.

Usage:
  init_brain.py PROJECT_DIR --name NAME --goal GOAL [--dir-name brain] [--install-git-hook] [--date YYYY-MM-DD]
  init_brain.py PROJECT_DIR --upgrade-hooks [--dir-name brain]

Init creates the folder layout, SCHEMA.md and AGENTS.md from the skill, PROJECT.md, HOT.md, one empty registry per
entity type, today's journal file, and copies the scripts and the hook wrappers into .hooks/ so the project works
without the skill installed. It refuses to run if the brain already exists.

--upgrade-hooks re-copies the scripts, hook wrappers and settings example into an existing brain's .hooks/ (and
refreshes the git pre-commit hook if it is ours), regenerates INDEX/ROADMAP/BACKLOG and runs the full check. It
never touches SCHEMA.md, AGENTS.md or the notes: when the skill's templates differ from them it says so, and the
schema is migrated through the maintenance workflow.
"""

from __future__ import annotations

import argparse
import datetime as dt
import shutil
import stat
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate  # noqa: E402
from brain_lib import SCHEMA_RE, Brain, dump_document, load_schema, to_date  # noqa: E402

SKILL = Path(__file__).resolve().parent.parent
GIT_HOOK_MARKER = "Git pre-commit hook: run the full memory check"

SETTINGS_EXAMPLE = """{
  "hooks": {
    "SessionStart": [
      {
        "hooks": [{"type": "command", "command": "uv run --quiet --script \\"$CLAUDE_PROJECT_DIR/__BRAIN__/.hooks/claude_session_start.py\\""}]
      }
    ],
    "PostToolUse": [
      {
        "matcher": "Write|Edit",
        "hooks": [{"type": "command", "command": "uv run --quiet --script \\"$CLAUDE_PROJECT_DIR/__BRAIN__/.hooks/claude_post_write.py\\""}]
      }
    ],
    "Stop": [
      {
        "hooks": [{"type": "command", "command": "uv run --quiet --script \\"$CLAUDE_PROJECT_DIR/__BRAIN__/.hooks/claude_stop_hot.py\\""}]
      }
    ]
  }
}
"""


def install_hooks(brain: Path, dir_name: str) -> list[str]:
    """Copy the scripts and hook wrappers into .hooks/; return the files there that the skill no longer ships."""
    hooks = brain / ".hooks"
    hooks.mkdir(parents=True, exist_ok=True)
    shipped = {"claude-settings.example.json", ".gitignore", "__pycache__"}
    for src in sorted((SKILL / "scripts").glob("*.py")):
        if src.name != "init_brain.py":
            shutil.copy(src, hooks / src.name)
            shipped.add(src.name)
    for src in sorted((SKILL / "scripts" / "hooks").glob("*")):
        if src.is_file():
            shutil.copy(src, hooks / src.name)
            shipped.add(src.name)
    (hooks / "claude-settings.example.json").write_text(
        SETTINGS_EXAMPLE.replace("__BRAIN__", dir_name), encoding="utf-8"
    )
    (hooks / ".gitignore").write_text("__pycache__/\n", encoding="utf-8")
    for p in hooks.glob("*.py"):
        p.chmod(p.stat().st_mode | stat.S_IEXEC)
    return sorted(p.name for p in hooks.iterdir() if p.name not in shipped)


def git_hook_script(dir_name: str) -> str:
    return (
        (SKILL / "scripts" / "hooks" / "git_pre_commit.sh")
        .read_text(encoding="utf-8")
        .replace("__BRAIN__", dir_name)
    )


def write_generated(brain: Path) -> None:
    for name, text in generate.render_all(Brain(brain)).items():
        (brain / name).write_text(text, encoding="utf-8")


def full_check(brain: Path) -> int:
    r = subprocess.run(
        [
            sys.executable,
            str(brain / ".hooks" / "check.py"),
            "--brain",
            str(brain),
            "--level",
            "full",
        ],
        capture_output=True,
        text=True,
    )
    print(r.stdout.strip())
    return r.returncode


def upgrade(project: Path, brain: Path, dir_name: str) -> int:
    if not (brain / "SCHEMA.md").exists():
        print(f"{brain} is not initialised; run init first")
        return 1
    extra = install_hooks(brain, dir_name)
    print(f"upgraded {brain / '.hooks'}")
    if extra:
        print(
            "files in .hooks/ the skill no longer ships (remove them if unused): "
            + ", ".join(extra)
        )
    target = project / ".git" / "hooks" / "pre-commit"
    if target.exists() and GIT_HOOK_MARKER in target.read_text(encoding="utf-8", errors="ignore"):
        target.write_text(git_hook_script(dir_name), encoding="utf-8")
        print("refreshed git pre-commit hook")
    template = SCHEMA_RE.search(
        (SKILL / "references" / "schema.md").read_text(encoding="utf-8")
    ).group(1)
    current = SCHEMA_RE.search((brain / "SCHEMA.md").read_text(encoding="utf-8"))
    if current is None or current.group(1) != template:
        print(
            "SCHEMA.md differs from the skill's template (references/schema.md): compare them and migrate through workflow 6 if wanted"
        )
    agents = (
        (SKILL / "references" / "templates" / "AGENTS.md")
        .read_text(encoding="utf-8")
        .replace("__BRAIN__", dir_name)
    )
    if (brain / "AGENTS.md").read_text(encoding="utf-8") != agents:
        print(
            "AGENTS.md differs from the skill's template (references/templates/AGENTS.md): review the differences with the user"
        )
    write_generated(brain)
    return full_check(brain)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--name")
    ap.add_argument("--goal")
    ap.add_argument("--dir-name", default="brain")
    ap.add_argument("--install-git-hook", action="store_true")
    ap.add_argument("--upgrade-hooks", action="store_true")
    ap.add_argument("--date")
    args = ap.parse_args(argv)
    project = Path(args.project).resolve()
    brain = project / args.dir_name
    if args.upgrade_hooks:
        return upgrade(project, brain, args.dir_name)
    if not args.name or not args.goal:
        ap.error("--name and --goal are required to initialise a brain")
    today = to_date(args.date) if args.date else dt.date.today()
    if (brain / "SCHEMA.md").exists():
        print(
            f"{brain} already initialised; use the maintenance workflow (or --upgrade-hooks) instead"
        )
        return 1

    for d in (
        "wiki/registries",
        "wiki/sources",
        "wiki/tasks",
        f"journal/{today:%Y}/{today:%m}",
        "deliverables",
    ):
        (brain / d).mkdir(parents=True, exist_ok=True)

    shutil.copy(SKILL / "references" / "schema.md", brain / "SCHEMA.md")
    agents = (SKILL / "references" / "templates" / "AGENTS.md").read_text(encoding="utf-8")
    (brain / "AGENTS.md").write_text(agents.replace("__BRAIN__", args.dir_name), encoding="utf-8")

    (brain / "PROJECT.md").write_text(
        dump_document(
            {"type": "project", "name": args.name, "goal": args.goal, "updated": today},
            f"\n# {args.name}\n\n{args.goal}\n\n## Stack and conventions\n\n(to fill: pointers to the registries, not a copy of them)\n",
        ),
        encoding="utf-8",
    )

    schema = load_schema(brain)
    for etype, spec in schema["entity_types"].items():
        (brain / "wiki" / "registries" / f"{spec['registry']}.md").write_text(
            dump_document(
                {"type": "registry", "entity_type": etype, "entities": []},
                f"\nDeclared {spec['registry']}. Add entries with `.hooks/new.py entity {etype}`.\n",
            ),
            encoding="utf-8",
        )

    jpath = brain / "journal" / f"{today:%Y}" / f"{today:%m}" / f"{today:%Y-%m-%d}.md"
    jpath.write_text(
        dump_document(
            {"type": "journal", "date": today, "touched": []}, "\n- Memory initialised.\n"
        ),
        encoding="utf-8",
    )
    # written last: the hooks treat any memory file newer than HOT.md as not yet summarised
    (brain / "HOT.md").write_text(
        dump_document(
            {"type": "hot", "updated": today},
            "\n# Hot context\n\nMemory initialised. Nothing to resume yet.\n",
        ),
        encoding="utf-8",
    )

    install_hooks(brain, args.dir_name)
    write_generated(brain)

    if args.install_git_hook:
        git_dir = project / ".git"
        target = git_dir / "hooks" / "pre-commit"
        if git_dir.is_dir() and not target.exists():
            target.parent.mkdir(exist_ok=True)
            target.write_text(git_hook_script(args.dir_name), encoding="utf-8")
            target.chmod(target.stat().st_mode | stat.S_IEXEC)
            print("installed git pre-commit hook")
        else:
            print(
                "git hook not installed (no .git directory, or a pre-commit hook already exists): merge .hooks/git_pre_commit.sh by hand"
            )

    rc = full_check(brain)
    print(f"initialised {brain}")
    return rc


if __name__ == "__main__":
    sys.exit(main())

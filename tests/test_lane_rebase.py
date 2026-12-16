"""Tests for `make lane-rebase-heal` (issue #7171).

The repo pattern from tests/test_lane_preflight.py: a real git repo with a real Makefile
whose render and gate targets the test controls, and a real bare origin so `origin/main`
moves for real.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

from scripts import lane_rebase as lr


def _git(root: Path, *args: str) -> "subprocess.CompletedProcess[str]":
    return subprocess.run(["git", *args], cwd=str(root), check=True,
                          capture_output=True, text=True)


_MAKEFILE = """\
changes-index:
\t@echo lane-rendered > CHANGES.md
wiki-graph:
\t@mkdir -p data && echo graph > data/wiki-graph.json
wiki-index-build:
\t@mkdir -p agent-wiki && echo index > agent-wiki/INDEX.md
wiki-entity-build:
\t@mkdir -p agent-wiki/entities && echo entity > agent-wiki/entities/x.md
fleet-map-table:
\t@mkdir -p docs && echo table > docs/FLEET-SOP.md
lint:
\t@true
check-workflows:
\t@true
check-wiring:
\t@true
check-docs:
\t@true
check-pr-hygiene:
\t@true
openspec-tasks-check:
\t@true
"""


def _repo(tmp_path: Path) -> Path:
    origin = tmp_path / "origin"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)],
                   check=True, capture_output=True)
    seed = tmp_path / "seed"
    seed.mkdir()
    _git(seed, "init", "-q", "-b", "main")
    _git(seed, "config", "user.email", "t@example.com")
    _git(seed, "config", "user.name", "T")
    (seed / "Makefile").write_text(_MAKEFILE)
    (seed / "README.md").write_text("source\n")
    _git(seed, "add", "-A")
    _git(seed, "commit", "-qm", "init")
    _git(seed, "push", "-q", str(origin), "main:main")
    work = tmp_path / "work"
    subprocess.run(["git", "clone", "-q", str(origin), str(work)], check=True,
                   capture_output=True)
    _git(work, "config", "user.email", "t@example.com")
    _git(work, "config", "user.name", "T")
    return work


def _push_main_change(origin: Path, tmp_path: Path, filename: str, content: str) -> None:
    """Someone lands a change on main through the bare origin."""
    other = tmp_path / "other"
    subprocess.run(["git", "clone", "-q", str(origin), str(other)], check=True,
                   capture_output=True)
    _git(other, "config", "user.email", "o@example.com")
    _git(other, "config", "user.name", "O")
    p = other / filename
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content)
    _git(other, "add", "-A")
    _git(other, "commit", "-qm", "main move")
    _git(other, "push", "-q", "origin", "main:main")


def test_derived_conflict_is_auto_resolved_re_rendered_and_gated(tmp_path):
    """A lane whose machine-rendered CHANGES.md clashes with main's move heals end-to-end:
    auto-resolve to main, mandated re-render, all fast gates green, zero markers."""

    # Given a lane with a lane-side CHANGES.md commit and main moving on the same file
    work = _repo(tmp_path)
    origin = tmp_path / "origin"
    (work / "CHANGES.md").write_text("lane hand edit\n")
    (work / "scripts").mkdir()
    (work / "scripts" / "lane_tool.py").write_text("print(1)\n")
    _git(work, "add", "-A")
    _git(work, "commit", "-qm", "lane: touched the derived table")
    _push_main_change(origin, tmp_path, "CHANGES.md", "main hand edit\n")
    _git(work, "fetch", "-q", "origin")

    # When the heal runs
    rc, _ = lr.heal(work, fetch=False)

    # Then it reports OK, the tree carries the re-render (not a hand-merge), and no marker
    assert rc == 0
    assert (work / "CHANGES.md").read_text().strip() == "lane-rendered"
    assert "<<<<<<<" not in (work / "CHANGES.md").read_text()
    out = _git(work, "log", "--oneline").stdout
    assert "main move" in out and "lane: touched" in out


def test_source_conflict_stops_and_names_the_file_rebase_preserved(tmp_path):
    """A conflict outside the machine-rendered set is never auto-resolved: the heal stops,
    names the file, and leaves the rebase in progress for the human."""

    # Given a lane whose README.md clashes with main's README.md
    work = _repo(tmp_path)
    origin = tmp_path / "origin"
    (work / "README.md").write_text("lane source edit\n")
    _git(work, "add", "-A")
    _git(work, "commit", "-qm", "lane: source edit")
    _push_main_change(origin, tmp_path, "README.md", "main source edit\n")
    _git(work, "fetch", "-q", "origin")

    # When the heal runs
    rc, source = lr.heal(work, fetch=False)

    # Then it stopped on the named source file with the rebase still in progress
    assert rc == 2
    assert source == ["README.md"]
    assert (work / ".git" / "rebase-merge").exists() or (work / ".git" / "rebase-apply").exists()


def test_dry_prints_the_plan_and_mutates_nothing(tmp_path):
    """DRY=1 is a read-only preview: HEAD, the tree and the rebase state are untouched."""

    # Given main is ahead of a clean lane
    work = _repo(tmp_path)
    origin = tmp_path / "origin"
    _push_main_change(origin, tmp_path, "data/wiki-graph.json", "main graph\n")
    _git(work, "fetch", "-q", "origin")
    before = _git(work, "rev-parse", "HEAD").stdout.strip()

    # When the heal runs in dry mode
    rc, _ = lr.heal(work, dry=True)

    # Then the plan is printed and nothing changed
    assert rc == 0
    assert _git(work, "rev-parse", "HEAD").stdout.strip() == before
    assert not (work / ".git" / "rebase-merge").exists()


def test_a_dirty_tree_is_refused(tmp_path):
    """Same discipline as lane-preflight: a verdict must describe the pushed tree."""

    # Given a lane with uncommitted changes
    work = _repo(tmp_path)
    (work / "CHANGES.md").write_text("uncommitted\n")

    # When the heal runs
    rc, _ = lr.heal(work, fetch=False)

    # Then it refuses to run
    assert rc == 1


def test_already_current_is_a_noop(tmp_path):
    """A lane that already contains origin/main skips the rebase and still renders+gates."""

    # Given a lane at (or ahead of) origin/main
    work = _repo(tmp_path)

    # When the heal runs
    rc, _ = lr.heal(work, fetch=False)

    # Then it succeeds without rebasing
    assert rc == 0

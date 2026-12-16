#!/usr/bin/env python3
"""`make lane-rebase-heal` — one command from "main moved" to "gates green, commit and push".

issue #7171: a lane with machine-rendered files in it goes red on every rebase, and the
repair today is a hand-assembled sequence of auto-resolves and re-renders. Measured on
2026-12-15: six lanes rebased as main moved twice; #7168 went derived-red twice, #6346
three times (one leak was a half-resolved `--ours` that committed conflict markers), and
each paid its own by-hand render + gate cycle. This target does that repair with two
guarantees the hand sequence did not have: only machine-rendered files are ever
auto-resolved (to the main side — the render stage rewrites them whole afterward), and a
conflict on any other file stops the heal with the rebase state preserved and the filename
named.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

# Files written only by `make` renders. These are the ONLY files `lane-rebase-heal`
# auto-resolves, always to the main side, because the render stage below regenerates
# them from the healed tree — a hand-merge of two renders is exactly how markers leak.
MACHINE_RENDERED = frozenset({
    "CHANGES.md",
    "agent-wiki/log.md",
    "docs/FLEET-SOP.md",
})
MACHINE_RENDERED_PREFIXES = ("agent-wiki/entities/", "data/wiki-graph")

RENDERS = ("changes-index", "wiki-graph", "wiki-index-build", "wiki-entity-build",
           "fleet-map-table")
HEAL_GATES = ("lint", "check-workflows", "check-wiring", "check-docs",
              "check-pr-hygiene", "openspec-tasks-check")


def is_machine_rendered(path: str) -> bool:
    return path in MACHINE_RENDERED or path.startswith(MACHINE_RENDERED_PREFIXES)


def _git(root: Path, *args: str, check: bool = False) -> subprocess.CompletedProcess:
    import os
    env = dict(os.environ, GIT_EDITOR="true")
    return subprocess.run(  # proc-allow: direct subprocess call site, tracked remainder for issue #797 (migrate onto scripts/proc.py in a per-module batch)
        ["git", *args], cwd=str(root), check=check,
        capture_output=True, text=True, env=env)


def unmerged_files(root: Path) -> list[str]:
    out = _git(root, "diff", "--name-only", "--diff-filter=U").stdout
    return [l.strip() for l in out.splitlines() if l.strip()]


def rebase_onto_main(root: Path) -> "tuple[int, list[str]]":
    """Rebase onto origin/main, auto-resolving derived conflicts; (rc, source_conflicts).

    rc=0 rebase done (or already current), rc=1 rebase refused (dirty tree), rc=2 a
    conflict outside the machine-rendered set — the rebase is left in progress, the
    files named. A lane that already contains origin/main is a no-op success.
    """
    dirty = _git(root, "status", "--porcelain").stdout.strip()
    if dirty:
        print("[rebase-heal] FAILED: the working tree is dirty; commit or stash first "
              "so the heal describes the pushed tree (same rule as lane-preflight, "
              "issue #1058)", file=sys.stderr)
        return 1, []
    ancestor = _git(root, "merge-base", "--is-ancestor", "origin/main", "HEAD")
    if ancestor.returncode == 0:
        print("[rebase-heal] branch already contains origin/main — nothing to rebase")
        return 0, []
    print("[rebase-heal] rebasing onto origin/main",
          _git(root, "rev-parse", "--short", "origin/main").stdout.strip())
    res = _git(root, "rebase", "origin/main")
    while res.returncode != 0:
        u = unmerged_files(root)
        if not u:
            print("[rebase-heal] FAILED: rebase stopped without file-level conflicts; "
                  "see `git rebase --status`", file=sys.stderr)
            return 2, []
        derived = [f for f in u if is_machine_rendered(f)]
        source = [f for f in u if not is_machine_rendered(f)]
        if source:
            print("[rebase-heal] STOP: these files are not machine-rendered, so they are "
                  "NOT auto-resolved — resolve them yourself and `git rebase --continue`, "
                  "or `git rebase --abort`:", file=sys.stderr)
            for f in source:
                print(f"  {f}", file=sys.stderr)
            return 2, source
        for f in derived:
            # during a rebase "ours" is the upstream (origin/main) side — exactly the
            # side whose render is authoritative until the lane's own render rewrites it
            _git(root, "checkout", "--ours", "--", f)
            _git(root, "add", "--", f)
        print(f"[rebase-heal] auto-resolved {len(derived)} machine-rendered file(s) to the "
              f"main side: {' '.join(derived)}")
        res = _git(root, "rebase", "--continue")
    return 0, []


def render(root: Path) -> list[str]:
    """Run the mandated render order; return the failing targets (empty list = all green)."""
    failed = []
    for target in RENDERS:
        proc = subprocess.run(  # proc-allow: direct subprocess call site, tracked remainder for issue #797 (migrate onto scripts/proc.py in a per-module batch)
            ["make", target], cwd=str(root), capture_output=True, text=True)
        if proc.returncode != 0:
            failed.append(target)
            print(f"[rebase-heal] {target}: rc={proc.returncode}", file=sys.stderr)
        else:
            print(f"[rebase-heal] {target}: rc=0")
    return failed


def heal(root: Path = REPO, *, dry: bool = False, fetch: bool = True) -> "tuple[int, list[str]]":
    if fetch and not dry:
        _git(root, "fetch", "origin", "main")
    if dry:
        behind = _git(root, "rev-list", "--count", "HEAD..origin/main").stdout.strip()
        print(f"[rebase-heal] DRY: origin/main is {behind} commit(s) ahead of HEAD; would "
              f"rebase, auto-resolve only machine-rendered conflicts, then render "
              f"{' '.join(RENDERS)} and run {' '.join(HEAL_GATES)} — nothing mutated")
        return 0, []
    rc, source = rebase_onto_main(root)
    if rc != 0:
        return rc, source
    failed_render = render(root)
    if failed_render:
        print(f"[rebase-heal] FAILED: render red on {' '.join(failed_render)}", file=sys.stderr)
        return 1, []
    failed_gates = []
    for gate in HEAL_GATES:
        proc = subprocess.run(  # proc-allow: direct subprocess call site, tracked remainder for issue #797 (migrate onto scripts/proc.py in a per-module batch)
            ["make", gate], cwd=str(root), capture_output=True, text=True)
        print(f"[rebase-heal] {gate}: rc={proc.returncode}")
        if proc.returncode != 0:
            failed_gates.append(gate)
    if failed_gates:
        print(f"[rebase-heal] FAILED ({len(failed_gates)}): {' '.join(failed_gates)} — commit "
              f"the re-rendered tree first if the failures are derived-state only",
              file=sys.stderr)
        return 1, []
    print("[rebase-heal] OK: rebased, rendered, gates green — commit any re-rendered files "
          "and push")
    return 0, []


def main(argv: list[str]) -> int:
    dry = "--dry" in argv or "--DRY" in argv
    no_fetch = "--no-fetch" in argv
    return heal(dry=dry, fetch=not no_fetch)[0]


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

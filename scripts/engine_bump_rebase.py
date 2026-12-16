#!/usr/bin/env python3
"""CI entrypoint: rebase open engine-bump PRs onto the latest upstream main.

Issue #208: the engine-bump workflow (`.github/workflows/engine-bump.yml`)
opens a `chore/engine-bump-<id>` PR per changed engine, but nothing kept those
PRs current with `main` except the watch-loop dispatcher's host crontab. This
script is the PURE CI path: it lists the open `chore/engine-bump-*` PRs on
`asimov-agent/llgenie` via the GitHub API and, for each one that is behind
`main`, calls the SAME shared sync logic the dispatcher uses
(`scripts/engine_bump_sync.py`) to forward-merge the latest `main` into the
branch and force-with-lease-push it back.

Run by `.github/workflows/engine-bump-rebase.yml` (daily cron) with the owner
PAT (`secrets.BUMP_TOKEN`). `--dry` prints what it would do without pushing.

Usage:
    python3 scripts/engine_bump_rebase.py [--dry] [--repo <path>]
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
import urllib.request

# `python3 scripts/engine_bump_rebase.py` puts scripts/ on sys.path, so the
# package import below is missing unless the repo root is added first.
# Run 38318141627 died here with ModuleNotFoundError.
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
_SCRIPTS = os.path.dirname(os.path.abspath(__file__))
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import bot_claims  # noqa: E402  the shared claim protocol (issues #279/#285)
import bot_preflight  # noqa: E402  the ONE stamp authority (#2050) — #7288 re-stamps after push
import proc  # noqa: E402  the ONE subprocess policy (#797) for the guarded seam call

from scripts.engine_bump_sync import (
    UPSTREAM_SLUG,
    is_engine_bump_pr,
    sync_pr_with_main,
    upstream_main,
)

API = f"https://api.github.com/repos/{UPSTREAM_SLUG}"

#: This bot, as the claim marker names it. It rebases PRs the ENGINE-BUMP bot opened, so it is a
#: second writer on branches another bot owns: it claims each PR before it pushes and releases it
#: when it is done (issues #279/#285, scripts/bot_claims.py).
BOT = "engine-bump-rebase"


def load_token() -> str:
    for var in ("GITHUB_TOKEN", "GH_TOKEN"):
        if os.environ.get(var):
            return os.environ[var]
    raise SystemExit("[engine-bump-rebase] no GITHUB_TOKEN/GH_TOKEN found")


TOK = load_token()
HEADER = {"Authorization": f"Bearer {TOK}", "Accept": "application/vnd.github+json"}


def api(path: str) -> list | None:
    req = urllib.request.Request(API + path, headers=HEADER)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read()
            return json.loads(raw) if raw else None
    except Exception:
        return None  # fail closed: any API problem -> don't act


def post(path: str, body: dict) -> bool:
    """POST to the API (a claim is a comment). Fail closed: a claim that cannot be posted means this
    bot must not touch the PR - an unannounced push is what the protocol exists to prevent."""
    data = json.dumps(body).encode()
    req = urllib.request.Request(API + path, data=data, headers={**HEADER, "Content-Type": "application/json"},
                                 method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30):
            return True
    except Exception as exc:
        log(f"    could not post to {path}: {exc}")
        return False


def held_by_another_bot(n: int) -> str | None:
    """A reason to leave this PR alone, or None (scripts/bot_claims.py)."""
    comments = api(f"/issues/{n}/comments")
    return bot_claims.occupied(comments if isinstance(comments, list) else None, BOT,
                               ttl=bot_claims.PR_CLAIM_TTL)


def dead_vehicle_reason(n: int) -> str | None:
    """A closed / merged / unreadable PR the force-push must not touch, or None (issue #1733).

    `sync_pr_with_main` then force-with-lease-pushes to the branch, and `--force-with-lease`
    guards a moved branch TIP, not a closed/merged PR: a PR can MERGE between the API list this
    script read at the top of the loop (`/pulls?state=open`) and the sync push a moment later. A
    push onto a MERGED PR's branch is an incident-class action on a dead vehicle — the push is
    discarded, the merge state reads as a null-state trap, and the loop re-verifies a closed PR.
    Re-read the LIVE PR at the only moment that matters and refuse on closed / merged / unreadable.
    """
    pr = api(f"/pulls/{n}")
    if not isinstance(pr, dict):
        return "could not re-read the PR on the live API — refusing the force-push (fail closed)"
    state = pr.get("state")
    merged = pr.get("merged")
    if state != "open" or merged is True:
        return (f"PR #{n} is no longer open at push time "
                f"(state={state!r} merged={merged!r}) — refusing the force-push onto a dead "
                f"vehicle (issue #1733)")
    return None


def claim(n: int) -> bool:
    return post(f"/issues/{n}/comments", {"body": bot_claims.claim_comment(
        BOT, "rebase", dt.datetime.now(dt.timezone.utc), ttl=bot_claims.PR_CLAIM_TTL)})


def release(n: int, ok: bool) -> None:
    post(f"/issues/{n}/comments", {"body": bot_claims.done_comment(
        BOT, dt.datetime.now(dt.timezone.utc), "rebased" if ok else "gave-up")})


def open_engine_bump_prs() -> list:
    """The open PRs whose head ref is a `chore/engine-bump-*` branch."""
    prs = api("/pulls?state=open&per_page=100")
    if not isinstance(prs, list):
        return []
    return [pr for pr in prs if isinstance(pr, dict) and is_engine_bump_pr(pr)]


def pr_is_behind(pr, repo: str, run_git=None, log=None) -> bool:
    """True if the PR head is BEHIND the LIVE upstream main head, or unverifiable (never merge those).

    Compare against the LIVE upstream main head (the ref the workflow fetches in its
    checkout, `upstream_main(repo)`) rather than GitHub's possibly-stale recorded
    `pr['base']['sha']`: a stale recorded base is an older ancestor of the head, so
    GitHub's compare API reports `ahead` and a genuinely-behind engine-bump PR is
    skipped (issue #2383 — the #2266 shape). Resolve the live main head SHA from
    git and compare the PR head against that.
    """
    if run_git is None:
        run_git = lambda *a, **k: subprocess.run(  # noqa: E731  same default as sync_pr_with_main  # proc-allow: direct subprocess call site (default run_git helper), tracked remainder for issue #797
            ["git", "-C", repo, *a], capture_output=True, text=True, **k)
    main_ref = upstream_main(repo, run_git, log)
    resolved = run_git("rev-parse", main_ref)
    main_sha = (resolved.stdout or "").strip()
    if resolved.returncode != 0 or not main_sha:
        return True  # cannot resolve the live main head -> behave as behind (fail closed)
    cmp = api(f"/compare/{main_sha}...{pr['head']['sha']}")
    if not isinstance(cmp, dict):
        return True
    return cmp.get("status") not in ("identical", "ahead")


def run_git(repo: str, *args) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)  # proc-allow: direct subprocess call site, tracked remainder for issue #797 (migrate onto scripts/proc.py in a per-module batch)


def log(msg: str) -> None:
    print(msg, flush=True)


def restamp_after_push(pr, repo: str, run_git, log) -> str:
    """Re-stamp the body's `AGENTS:`/`BASE:` pair after a successful rebase+push (issue #7288).

    The measured defect: this lane force-pushed rebased heads but never touched the bodies, so
    the `AGENTS:` sha named the PREVIOUS head; once GitHub's clone GC'd the orphan,
    `scope/check-pr-agents-line` reddened every bump lane at once (run 49837129901, five lanes).
    Measure through the ONE stamp authority (`bot_preflight.stamp_body`) at
    `git merge-base origin/main <new head>` — a main-reachable commit that stays reachable
    through any further force-push — and write only through the guarded seam
    (`scripts/pr_body_write.py`, issue #2131). A refused stamp or refused write is tallied,
    logged, and NEVER rolls back the rebase that already landed.
    """
    import tempfile  # noqa: PLC0415  same-module-only use of a stdlib tempfile

    n = pr["number"]
    live = api(f"/pulls/{n}")
    if not isinstance(live, dict) or not live.get("body"):
        log(f"  PR#{n}: could not re-read the live body — left unstamped (fail closed)")
        return "unrestamped"
    mb = run_git("merge-base", "origin/main", live["head"]["sha"])
    mb_sha = (mb.stdout or "").strip()
    if mb.returncode != 0 or not mb_sha:
        log(f"  PR#{n}: could not measure the merge-base with origin/main — left unstamped")
        return "unrestamped"
    show = run_git("show", f"{mb_sha}:AGENTS.md")
    if show.returncode != 0 or not show.stdout:
        log(f"  PR#{n}: could not read AGENTS.md at {mb_sha[:9]} — left unstamped")
        return "unrestamped"
    text = show.stdout
    record = {
        "main": mb_sha,
        "agents_bytes": len(text.encode()),
        "agents_lines": len(text.splitlines()),
    }
    try:
        stamped = bot_preflight.stamp_body(live["body"], record)
    except Exception as exc:  # bot_preflight.PreflightError — the authority refuses a bad pair
        log(f"  PR#{n}: the stamp authority refused ({exc}); the live body stands")
        return "unrestamped"
    tmp = tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8")
    tmp.write(stamped)
    tmp.close()
    try:
        out = proc.run_checked([sys.executable, os.path.join(_SCRIPTS, "pr_body_write.py"),
                                "--repo", UPSTREAM_SLUG, "--pr", str(n), "--new", tmp.name])
    except proc.ProcError as exc:
        log(f"  PR#{n}: the guarded seam refused the re-stamp write ({exc}); the live body stands")
        return "unrestamped"
    finally:
        os.unlink(tmp.name)
    if "no write:" in out:
        log(f"  PR#{n}: the live body already carries the merge-base stamp; nothing written")
    else:
        log(f"  PR#{n}: re-stamped to {mb_sha[:9]} (merge-base with origin/main)")
    return "restamped"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dry", action="store_true", help="print what would be done, push nothing")
    ap.add_argument("--repo", default=os.getcwd(), help="the llgenie checkout (default: cwd)")
    args = ap.parse_args()

    prs = open_engine_bump_prs()
    if not prs:
        log("[engine-bump-rebase] no open engine-bump PRs")
        return 0

    rebased = 0
    restamped = 0
    for pr in prs:
        n = pr["number"]
        ref = pr["head"]["ref"]
        if not pr_is_behind(pr, args.repo, lambda *a: run_git(args.repo, *a)):
            log(f"  PR#{n} ({ref}): not behind main — skip")
            continue
        held = held_by_another_bot(n)
        if held:
            log(f"  PR#{n} ({ref}): {held} — skip")
            continue
        log(f"  PR#{n} ({ref}): behind main — rebasing onto the upstream main")
        if args.dry:
            log(f"    [dry] would forward-merge the upstream main into {ref} and push")
            continue
        # Announce BEFORE the push, so the bots that write to this branch too (the fix-bot, the
        # rebase-bot) can see it is taken; release below, whatever the outcome.
        if not claim(n):
            log(f"  PR#{n} ({ref}): could not post the claim — left alone (the protocol is the point)")
            continue
        # A PR can MERGE between the `state=open` list above and this sync push (issue #1733).
        # Re-read the LIVE PR at the only moment that matters and refuse a dead vehicle before
        # `sync_pr_with_main` force-with-lease-pushes onto its branch.
        dead = dead_vehicle_reason(n)
        if dead:
            log(f"  PR#{n} ({ref}): {dead}")
            release(n, ok=False)  # a `gave-up` marker, never `rebased`
            continue
        ok = bool(sync_pr_with_main(pr, args.repo, lambda *a: run_git(args.repo, *a), log))
        release(n, ok)
        if ok:
            rebased += 1
            if restamp_after_push(pr, args.repo, lambda *a: run_git(args.repo, *a), log) == "restamped":
                restamped += 1
            log(f"  PR#{n} ({ref}): rebased; CI will re-run")
        else:
            log(f"  PR#{n} ({ref}): rebase failed (conflict or push error) — left for a human")
    log(f"[engine-bump-rebase] done: {rebased} rebased ({restamped} re-stamped), "
        f"{len(prs)} open engine-bump PRs")
    return 0


if __name__ == "__main__":
    sys.exit(main())

# 2026-12-16 — engine-bump rebase re-stamps after every push (#7288)

Issue: #7288 — PR: (this lane).

## Verified against the spec

`openspec/changes/engine-bump-restamp-after-push`: after each successful rebase-and-push of an
open `chore/engine-bump-*` PR, `make engine-bump-rebase` re-stamps the live body's
`AGENTS:`/`BASE:` pair through the ONE stamp authority (`bot_preflight.stamp_body`), measured at
`git merge-base origin/main <new head>`, and writes only through the guarded seam
(`scripts/pr_body_write.py`, #2131). A refused stamp or refused write is tallied
(`restamped`/`unrestamped`) and never rolls back the landed rebase (exit stays 0).
`pytest tests/test_engine_bump_rebase.py -q` passes at the head (35 passed): loop restamps only
after a successful rebase; a refused seam logs and tallies with rc=0; the authority refuses a bad
pair without firing the seam; the happy path rewrites the pair flush-left and drops the orphaned
sha; an unreadable live body fails closed.

## Key decisions

- Root cause, measured: the daily rebase lane force-pushes rebased heads but never touched the
  bodies, so the body's `AGENTS:` sha named the PREVIOUS head; once GitHub's clone GC'd the
  orphan, `scope/check-pr-agents-line` reddened all five bump lanes at once (run 49837129901).
- Measure at the **merge-base**, not at origin/main or the new head: a main-reachable commit
  stays reachable through any further force-push on the branch, which is exactly the predicate
  the agents-line gate checks.
- Reuse only the existing authorities — the stamp function from
  [2026-10-28-bot-preflight.md](2026-10-28-bot-preflight.md) and the write seam from
  [2026-11-08-bot-pr-body-stamp-at-open.md](2026-11-08-bot-pr-body-stamp-at-open.md)'s lineage
  (`pr_body_write`, #2131) — no new stamp authority, no raw PATCH anywhere.
- Refusal is a tally, not a failure: the rebase already landed; a stale-but-live body must not
  undo it.

## Status

Lane pushed; the next daily `engine-bump-rebase` run re-stamps as it rebases, so bump lanes no
longer need a human re-seat after the lane churns their heads.

Related: [2026-11-05-bot-preflight-agents-base.md](2026-11-05-bot-preflight-agents-base.md).

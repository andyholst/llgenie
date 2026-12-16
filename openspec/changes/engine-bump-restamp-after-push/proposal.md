# Proposal: engine-bump-restamp-after-push

## Why

Issue #7288, measured 2026-12-16 on `main` `445eefc0d`: `make engine-bump-rebase` (the daily
forward-merge lane, `.github/workflows/engine-bump-rebase.yml` → `scripts/engine_bump_rebase.py`)
rebases and force-pushes each open `chore/engine-bump-*` PR but NEVER touches the body's
`AGENTS:`/`BASE:` provenance pair. Measured on #7145: after the machinery's 15:46:27Z force-push
(commit `1f4a09324`), the body cited `AGENTS: b068079d1…` — the PREVIOUS PR head — and once the
push made that object unreachable in GitHub's clone, `scope/check-pr-agents-line` reddened all
five bump lanes at once (run 49837129901): "the `AGENTS:` line cites b068079d1…, which is not a
commit in this clone". A bump lane can therefore never land while its own rebase machinery churns
its provenance line; the only escape was a human re-seat (done for all five lanes at
`445eefc0dd300fb239a79f5111e30c46769a23cf`).

## What Changes

- After a successful rebase+push of a bump PR, `engine_bump_rebase.py` re-stamps the live body's
  `AGENTS:`/`BASE:` pair through the ONE stamp authority (`bot_preflight.stamp_body`) measured at
  the fresh `merge-base(origin/main, <new head>)` — a main-reachable commit that stays reachable
  through any further force-push — and writes it only through the guarded seam (`pr_body_write`).
- A refused stamp or refused write is logged and counted (`restamped` / `unrestamped` tally),
  never fatal: the rebase already landed, and a stale-but-live body must not roll back a push.

## Impact

`scripts/engine_bump_rebase.py`; regression tests in `tests/test_engine_bump_rebase.py` (new);
capability: `engine-bump-rebase`. No workflow edits — the lane already calls the script.

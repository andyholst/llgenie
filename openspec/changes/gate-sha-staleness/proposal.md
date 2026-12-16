# Stop treating recorded commit shas as staleness predicates in the PR gates

Issue: #7038

## Why

CI gates compare commit shas recorded at creation time against the live tree, so a green,
byte-content-identical PR turns red purely because `origin/main` moved and the PR was rebased:

- `scripts/check_pr_hygiene.py::agents_line_findings` fails the PR when the `AGENTS:`-cited sha
  is not an ancestor of head or base, and fails `BASE:` when it resolves to a commit other than
  the `AGENTS:` one.
- `scripts/check_pr_acceptance.py` emits the blocking `tick-stale-head-unflagged` finding at three
  sites whenever a proof's `at patch <id>` binding does not match the live patch-id.

The repo already states the opposite policy in writing (#6677: "a commit sha named in a proof is
historical provenance and is never a stale head — currency is the CI run being green plus the
tests passing"; #3350: "compare COMMIT IDENTITY, not the literal spelling"; `check_pr_base.py`:
"exit 0 also for a STALE-BUT-CLEAN branch"). The gates contradict it and manufacture the rebase
treadmill: every main move rewrites the recorded shas, forcing a manual re-seat chore per lane.

## What Changes

- `agents_line_findings`: KEEP presence + format checks (`AGENTS:` line present and well-formed,
  `BASE:` line present and well-formed) and KEEP the fabrication guard (a cited token that is not
  a resolvable commit object in the clone still fails). DROP the ancestry test
  (`_is_ancestor(resolved, head/base)`) and DROP the `BASE`↔`AGENTS` identity comparison — they
  are staleness predicates, not creation discipline.
- `check_pr_acceptance.py`: DROP the three `tick-stale-head-unflagged` finding sites and the
  machinery that feeds only them: `_patch_currency_stale`, `_patch_bound_ids`,
  `_proven_head_current`, the `PATCH_BOUND` regex, and the already-dead `_bound_proof_heads`.
- KEEP `check_pr_base.py` untouched (it already implements stale-but-clean).
- KEEP `_proof_head_current` / `_lane_patch_id` — they feed the run-citation checks (a different
  finding family: a cited CI run must be green for the head), which #7038 does not touch.
- Creation-side writers stay untouched: `make bot-preflight` / `make bot-stamp-body` still record
  the shas; they become pure provenance, never predicates.

## Impact

- Affected gates: `check-pr-agents-line` (hygiene), `check-pr-acceptance` (body/commit checks).
- Affected tests: `tests/test_check_pr_hygiene.py`, `tests/test_check_pr_acceptance.py`.
- No API or data changes; no workflow changes.
- Affected docs: `docs/ARCHITECTURE.md`, `docs/BOTS.md` where they name the removed findings.

## Not covered

- Run-citation currency (`_run_citation_findings`): a cited CI run must still be green — that is
  evidence of behaviour, not a recorded hash.
- `check_pr_base.py` foreign-commit-leak detection (stale-tolerant already, unchanged).

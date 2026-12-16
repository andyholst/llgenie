# auto-merge: name the blocking required context when a PR is BLOCKED

## Why
`mergeStateStatus: BLOCKED` is the one auto-merge deferral that names no next action. Measured on #7162 (2026-12-15): the head carried a green latest attempt for all nine required contexts and `reviewDecision=APPROVED`, stayed BLOCKED across sweeps, and the deferral line (`blocked by a required check or review`) forced a manual 100-row check-run dig to find the offending context (or to learn there wasn't one).

## What Changes
- When the merge lane defers with `mergeStateStatus is BLOCKED`, `scripts/auto_merge.py` reads the default-branch required-status roster (ruleset, falling back to classic branch protection) and the head's check-runs, and appends one verdict per required context (latest attempt: conclusion if completed, else status; MISSING if never reported) to the deferral line and the PR deferral comment.
- Non-green contexts are called out; when all are green the note says so and names the async-state remedy.
- BLOCKED-only: other deferrals pay no extra API reads. Behavior is diagnosis only — the deferral semantics are unchanged.

## Impact
`scripts/auto_merge.py` (`_required_contexts`, `blocked_context_note`, one branch in `defer`); three tests in `tests/test_auto_merge.py` on the fake-gh harness (extended with `rulesets`/`protection` answers). No workflow or gate changes.

Closes #7169.

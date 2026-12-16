# auto-merge names the blocking required context when BLOCKED (#7169)

## What was verified against the spec

- `scripts/auto_merge.py` gained `_required_contexts` (ruleset roster first — `rulesets`
  list → detail with `required_status_checks` — falling back to classic branch protection)
  and `blocked_context_note` (latest attempt per required context from the head's
  check-runs: conclusion when completed, status when in flight, MISSING when never
  reported), wired into `defer` behind a `mergeStateStatus is BLOCKED` predicate only.
- `tests/test_auto_merge.py`: three Given/When/Then fixtures — a head whose newest
  `guard` attempt is `failure` and `ci-verdict` is `in_progress` (both named, a red
  non-required job NOT listed); all-required-green (says so, names the re-poll remedy);
  a `BEHIND` deferral that performs no ruleset read at all. The shared fake `gh` grew
  `rulesets` / `protection` answers. Full module: `pytest tests/test_auto_merge.py`
  rc=0, 150 passed in 263s (`VERIFY_CLOSURE_DELAY=0` — the 12-PR sweep test sleeps
  18s per PR through `verify_closure`'s real default, which is why unbounded local
  runs look hung; it is not a hang).

## Key decisions

- Diagnosis only: the deferral semantics are byte-identical; the breakdown is appended
  to the reason string, and when the roster or the check-runs are unreadable the deferral
  reads exactly as before — the lane must never fail a sweep on its own telemetry.
- The context roster is read live from the ruleset rather than hardcoded, so the note
  names what GitHub's `mergeStateStatus` is actually computed against; the protection
  fallback covers the classic-protection shape.
- Latest-attempt resolution keys on `(completed_at, id)` — the exact class of staleness
  that hid the offending context in the #7162 dig is newest-wins over attempts.

## Current status

PR against main; the module suite is green locally and the merge-lane workflow itself is
unchanged, so the PR's CI exercises the same lane code the note hooks into.

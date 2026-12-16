# 2026-12-15 — the PR gates stop treating recorded shas as staleness predicates (#7038, #7164)

## What was verified

- Symptom, measured in-session: lanes rebased onto a moved `origin/main` went RED on
  `check-pr-agents-line` ("the `AGENTS:` line cites …, which is not an ancestor of …") and on
  `check-pr-acceptance` (`tick-stale-head-unflagged` — a `(proven: … at patch <id>)` binding that
  no longer matched the live patch-id). Both were green, byte-content-identical changes; the only
  thing that had moved was `main`. Every rebase forced a manual re-seat chore + full re-poll —
  the treadmill #6677 had already declared illegitimate ("a commit sha named in a proof is
  historical provenance; currency is the CI run being green plus the tests passing").
- Fix in `scripts/check_pr_hygiene.py::agents_line_findings`: dropped the `_is_ancestor`
  (head/base) test and the `BASE`↔`AGENTS` commit-identity comparison; kept presence, format,
  and the fabrication guard (`rev-parse --verify` — a token that is no commit object still fails).
- Fix in `scripts/check_pr_acceptance.py`: removed the three `tick-stale-head-unflagged` sites and
  everything feeding only them (`_patch_currency_stale`, `_patch_bound_ids`,
  `_proven_head_current`, `PATCH_BOUND`, the already-dead `_bound_proof_heads`, `_sha_matches_any`).
  `_proof_head_current` and `_lane_patch_id` stay — they serve the run-citation checks
  (`tick-cites-red-run`, `tick-run-unreadable`), a different family: evidence about behaviour,
  not about hashes.
- Tests: the blocking assertions were flipped to assert non-blocking provenance behaviour
  (`test_pr_hygiene_agents_line.py`, `test_check_pr_acceptance.py`,
  `test_acceptance_writeback_reeval.py` — the ISSUE_PATCH_STALE fixtures now expect success); one
  test asserts the removed helpers no longer exist. 157 passed locally.

## Key decisions

- Presence/format/resolvability checks stay — they are creation discipline (#845, #792, #3265);
  only VALUE-vs-LIVE comparisons were removed. A forged sha still reddens; a stale-but-real sha
  never does.
- The `if green_heads: return out` early-return shape was preserved so nothing downstream of the
  removed check changed its behaviour.
- Dated wiki records naming `tick-stale-head-unflagged` were left untouched — they record what
  was true then.

## Status

OpenSpec change `gate-sha-staleness` validated; PR
https://github.com/asimov-agent/llgenie/pull/7164 carries the proof ticks; closes
https://github.com/asimov-agent/llgenie/issues/7038. The sibling lane for issue #7163 (hermetic
run-fixture fix) removes the last
live-API time bomb the sweep found in the same module (`run=42191377162` citing a run whose
conclusion flipped on retry — issue #7163).

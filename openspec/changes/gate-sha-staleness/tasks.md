# Tasks — gate-sha-staleness

- [x] 1. `check_pr_hygiene.py::agents_line_findings`: drop the head/base ancestry test and the
      `BASE`↔`AGENTS` identity comparison; keep presence/format findings and the
      not-a-commit-object fabrication guards; update the docstrings to name #7038.
- [x] 2. `check_pr_acceptance.py`: remove the three `tick-stale-head-unflagged` finding sites and
      the feeders that only serve them — `_patch_currency_stale`, `_patch_bound_ids`,
      `_proven_head_current`, `PATCH_BOUND`, dead `_bound_proof_heads`, and `_sha_matches_any` if
      it loses its last caller; keep `_proof_head_current`/`_lane_patch_id` (run-citation seam).
- [x] 3. Tests: flip the assertions that demand `tick-stale-head-unflagged` blocking into
      assertions that a stale patch-id binding does NOT block; delete tests of the removed helpers;
      add/keep a test that `agents_line_findings` passes a non-ancestor cited sha and fails a
      fabricated one; no skipped tests.
- [x] 4. Docs in the same commit: update `docs/ARCHITECTURE.md` and `docs/BOTS.md` where they name
      the removed findings; add the `agent-wiki/` dated record and the `docs/changes.d` row.
- [x] 5. Pre-push proofs at this head: `make lint`, `make check-wiring`, `make check-docs`,
      `pytest tests/test_pr_hygiene_agents_line.py tests/test_check_pr_acceptance.py
      tests/test_acceptance_writeback_reeval.py`, `make openspec-validate` — all rc=0
      (the full `make test-unit` runs in the PR's `linux / unit` stage, after rebasing onto
      #7163's hermetic-fixture fix).

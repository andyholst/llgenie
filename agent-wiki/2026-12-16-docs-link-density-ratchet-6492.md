# Docs link-density ratchet: sparse pages are tracked, falls are red (#6492, PR #7184)

## What was verified against the spec

- `scripts/doc_graph.py` gained `sparse_documents` (inbound < 2, the root map excepted),
  `cmd_baseline` (writes `data/docs-graph-baseline.json`) and `ratchet_findings` folded into
  `cmd_check`; `docs-links-report` prints the sparse census line.
- Census at `origin/main 7eb63cfa1` (measured `make docs-links-report`, rc=0): 5 sparse
  documents — `docs/CI/run-failure-reactor-verify-1498.md`, `docs/ENGINES.md`,
  `docs/RENOVATE.md`, `docs/TESTING.md`, `docs/VISION.md`; the seeded baseline holds exactly
  these, and `make check-docs-links` exits 0 ("the sparse set matches
  data/docs-graph-baseline.json").
- The ratchet semantics proved by 5 new unit tests (17 passed in `tests/test_doc_graph.py`):
  a page falling below the floor is RED naming it; an improved census is RED until the same
  lane refreshes (`make docs-graph-baseline`); a missing baseline is RED naming the seed
  remedy; the committed baseline equals the live census on the real tree.

## Key decisions

- Shrink-only ratchet shape (issue #6186 wiki orphans, #7179 feature-trace): the number may
  only move when the lane that moved it refreshes it — improvement drift is a finding, so
  the census never silently describes a tree that no longer exists.
- The root map is excluded from the sparse census by definition: nothing links into the map
  from inside the map; unreachable pages remain the existing (stronger) finding.

## Current status

- OpenSpec change `docs-link-density-ratchet` validates; all tasks ticked.
- Gates green locally; full unit battery proof lands in the PR body.

# Proposal: docs link-density ratchet

## Why

`make check-docs-links` proves reachability; a page with exactly one inbound link passes.
Measured at origin/main `7eb63cfa1` (`make docs-links-report`): 5 documents are sparse
(in<2): `docs/CI/run-failure-reactor-verify-1498.md`, `docs/ENGINES.md`,
`docs/RENOVATE.md`, `docs/TESTING.md`, `docs/VISION.md`. Each is one rewrite of its single
linker away from orphanhood, invisible to the gate until after the fact (issue #6492).

## What Changes

- `scripts/doc_graph.py`: `sparse_documents` (inbound < floor 2, root map excepted),
  `cmd_baseline` writing `data/docs-graph-baseline.json`, and `ratchet_findings` folded into
  `cmd_check` — a page that fell below the floor is RED, and a page that improved past it is
  RED until the same lane refreshes the baseline (shrink-only, same shape as the wiki orphan
  ratchet #6186 and the feature-trace ratchet #7179).
- `docs-links-report` prints the sparse census line (it already printed per-document in=).
- `make docs-graph-baseline` in `mk/ci.mk`.
- Seeded baseline committed at the 5-document census.

## Impact

- Affected capability: docs-graph (#6214) — ADDED requirement only.
- Files: `scripts/doc_graph.py`, `data/docs-graph-baseline.json`, `mk/ci.mk`,
  `tests/test_doc_graph.py` (+5 tests), `docs/BOTS.md`, wiki record.

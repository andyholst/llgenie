# Tasks

- [x] 1. `scripts/doc_graph.py`: SPARSE_FLOOR, `sparse_documents`, `cmd_baseline`, `ratchet_findings` folded into `cmd_check`; report prints the sparse census line
- [x] 2. `make docs-graph-baseline` target in `mk/ci.mk`
- [x] 3. Seed `data/docs-graph-baseline.json` at the 5-document census (7eb63cfa1)
- [x] 4. `tests/test_doc_graph.py` +5 ratchet tests green in the unit runner (17 passed)
- [x] 5. `docs/BOTS.md` documents `make docs-graph-baseline` (prose + generated table via `make bots-targets-index`)
- [x] 6. `make check-docs-links` green on the tree; drift probes red (covered by the unit tests)
- [x] 7. Wiki record + `docs/changes.d` row; derived artifacts re-rendered; gates green at the pushed head (proof in the PR body)

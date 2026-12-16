# Tasks — BLOCKED deferral context breakdown (#7169)

- [x] 1. Implemented `_required_contexts` + `blocked_context_note` in `scripts/auto_merge.py` and the BLOCKED-only branch in `defer`.
- [x] 2. Three fixture tests added to `tests/test_auto_merge.py` (red named, all-green named, non-BLOCKED pays no reads) — `pytest tests/test_auto_merge.py` rc=0 150 passed (VERIFY_CLOSURE_DELAY=0).
- [x] 3. Pre-push proofs measured at the final head: lint, check-wiring, check-docs, check-conflict-markers, check-wiki-graph rc=0 after derived re-renders and the wiki record + `docs/changes.d/` row; `make lane-preflight` OK; `make openspec-validate NAME=blocked-context-breakdown` passes.

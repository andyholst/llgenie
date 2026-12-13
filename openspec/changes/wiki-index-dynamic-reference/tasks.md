# Tasks — wiki-index-dynamic-reference (#6905)

- [x] 1. `scripts/wiki_index.py`: `STUB` constant, `build` renders to `agent-wiki/.build/index.md` and stops appending to the log, `find_violations` rewritten to stub-intact + buildability (no committed-render byte compare), `report` wording updated.
- [x] 2. `agent-wiki/index.md` replaced with the stub; `agent-wiki/.build/` added to `.gitignore`.
- [x] 3. `mk/gates.mk` help text updated for `wiki-index-build`, `wiki-index-report` and `check-wiki-index`.
- [x] 4. `scripts/lane_derived.py` `DERIVED_FILES` drops `agent-wiki/index.md` and `agent-wiki/log.md`; render order kept; `tests/test_lane_derived.py` updated (derived-set test + index-conflict-is-real test).
- [x] 5. `tests/test_wiki_index.py` rewritten for the stub semantics (stub-intact, build-not-commit, add/delete leaves the tree clean, build byte-identical, log append-only); `pytest tests/test_wiki_index.py tests/test_lane_derived.py` rc=0 (28 passed).
- [x] 6. `make openspec-validate NAME=wiki-index-dynamic-reference` rc=0; every task in this file ticked at the lane head.
- [x] 7. Gate battery green at the lane head: `make lane-preflight`, `make check-wiki-index`, `make check-wiki-graph`, `make check-wiki-entities`, `make check-docs`, `make check-wiki-schema`, `make lint` all rc=0.

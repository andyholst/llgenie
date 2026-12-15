# Tasks

- [x] 1. `make sync-registry` writes the new store: `generated_utc` `2026-12-03T19:29:20Z` -> `2026-12-09T20:56:40Z`, 120 models before and after (none added, none lost), `data/models.json`, `data/trending-README.md` + measurements/posts/README-link fixtures.
- [x] 2. `make check-registry` is green with the store committed: the store satisfies the vendored contract and `check-registry-keys` reports additive only (120 models, 0 note(s)).
- [x] 3. `make sync-quant-catalog` rewrites `data/trending-quant-catalog.json` + its fixture (93 models, 2,211 real quant links; the first sync had rendered ahead of the store and lost `gemma-4-e2b/MLX`, found by `check-quant-catalog`) and `make check-quant-catalog` is green.
- [x] 4. `make render-trend-list-matrix` rewrites `tests/fixtures/trend-list-matrix.json` (81 cases) + `tests/fixtures/hub-snapshot.json` (97 Hub answers) and `make check-trend-list-matrix` is green.
- [x] 5. `make render-engine-skill-gap` rewrites `data/engine-skill-gap.json` (50 engines, 18 shipped, known-unsupported 32, unresolved 0, models never offered 13) and `make check-engine-skill-gap` is green.
- [x] 6. `make skills-validate` is green (18 skills, 18 registry engines, 0 errors).
- [x] 7. The affected unit modules (`tests/test_trend_list_matrix.py`, `tests/test_hub_snapshot.py`, `tests/test_check_docs.py`) pass with the re-rendered fixtures (122 passed), after the first push's wrong render order was diagnosed and repaired.
- [x] 8. `make openspec-validate NAME=registry-sync-2026-12-09` exits 0, and `agent-wiki/` + `CHANGES.md` record the change.

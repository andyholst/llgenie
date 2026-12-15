# Registry sync from trending-local-llms 2026-12-09T20:56:40Z (#105, PR #7141)

## What was verified against the spec

- `make sync-registry` pulled `data/models.json` from `andyholst/trending-local-llms`
  at `generated_utc` 2026-12-09T20:56:40Z; `make sync-quant-catalog`,
  `make render-trend-list-matrix` and `make render-engine-skill-gap` then
  regenerated the derived artifacts **in the mandated order** (registry sync →
  quant catalog → trend matrix → engine-skill gap → skills-validate).
- The first push of this lane had rendered the derived fixtures in the wrong order,
  so `tests/fixtures/trend-list-matrix.json` lagged the synced model data —
  `Nanbeige4.3-33B`'s smallest-GGUF size differed (12 GB recorded vs 13 GB
  measured) and `test_trend_list_matrix[metal/24/{32,60,64}]` and
  `test_hub_snapshot` went red. Re-rendering from the synced tree reproduced both
  fixtures (81 matrix cases, 97 Hub answers) and the tests pass.
- `make skills-validate` reports 18 skills for 18 registry engines, 0 errors;
  `data/engine-skill-gap.json` was regenerated in the same pass and names no new
  unskilled engine (all unskilled entries are dated decisions in
  `data/unsupported-engines.json`).

## Key decisions

- No upstream re-fetch when repairing the render: the lane carries the
  2026-12-09T20:56:40Z snapshot; the fixtures were re-rendered from the tree's
  own `data/models.json` so the PR title's timestamp stays true.

## Current status

Pushed at head with `check-docs`, `check-trend-list-matrix`, `check-engine-skill-gap`
and the trend/hub test modules green locally; driving CI green for auto-merge.

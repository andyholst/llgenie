# llgenie follows the 2026-12-09T20:56:40Z trending store

## Why

The weekly `registry-sync` published a new vendored store — `generated_utc`
`2026-12-03T19:29:20Z` -> `2026-12-09T20:56:40Z` — while llgenie was still built
to the previous one. The store is 120 models before and after with **no model
added and none lost**: the movement is in per-model measurements, engine
versions, and the quant table (93 models, **2,211** real quant links tallied by
`make sync-quant-catalog`). A product built
to the old store serves yesterday's rankings, sizes, and variant availability;
its golden fixtures keep passing against rows upstream has already replaced.

## What changes

1. **The vendored store is the new one.** `make sync-registry` rewrites
   `data/models.json` and the README it is read with, from upstream master.
   `make check-registry` proves the store satisfies the vendored contract, its
   README order matches, and `check-registry-keys` reports additive only.
2. **Every derived table is re-rendered from that store, in order** —
   `make sync-quant-catalog` (93 files, 148 links),
   `make render-trend-list-matrix` (81 cases + the hub snapshot replay),
   `make render-engine-skill-gap` (50 engines, 18 shipped, 0 unresolved), then
   `make skills-validate` (18 skills, 18 registry engines, 0 errors).
3. **The render order is enforced by the tests, not by care.** The lane's first
   push rendered ahead of the quant sync and `metal/24/{32,60,64}` plus
   `test_hub_snapshot` went red against the new data; the mandated order
   (sync-registry -> sync-quant-catalog -> render-trend-list-matrix ->
   render-engine-skill-gap -> skills-validate) reproduced every fixture.

## Impact

- Affected specs: `registry-sync-store` (no requirement change — this sync is
  the requirement being exercised).
- Affected code: none — data and fixtures only.
- Affected tests: `tests/fixtures/trend-list-matrix.json`,
  `tests/fixtures/hub-snapshot.json`,
  `tests/fixtures/trending-quant-catalog.json`.

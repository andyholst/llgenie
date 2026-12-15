# registry-sync-store

## ADDED Requirements

### Requirement: The vendored store and every derived table describe the same registry

The vendored `data/models.json` SHALL be the store upstream published (its `generated_utc` is the
store's own stamp), and every table derived from it — `data/trending-quant-catalog.json` and its
fixture, `tests/fixtures/trend-list-matrix.json`, `tests/fixtures/hub-snapshot.json`,
`data/engine-skill-gap.json` — SHALL be the output of its generator reading that store, never a
hand-edited copy, and the generators SHALL run in the mandated order (registry sync ->
quant catalog -> trend-list matrix -> engine-skill gap -> skills-validate). `make check-registry`
SHALL confirm the store satisfies the vendored contract, that its README order matches it, and
that the sync lost nothing versus the committed copy.

WHEN the weekly sync rewrites the vendored store
THEN each generator rewrites its table from that store, and the checking targets agree with the
committed files.

#### Scenario: the regenerated tables match the store they were rendered from

Given the vendored store at `generated_utc` `2026-12-09T20:56:40Z` with 120 models and the
quant table at 93 models / 2,211 real quant links (tallied by `make sync-quant-catalog`)
When  each generator's `--check` mode reads the committed tables
Then  every check exits 0: the registry satisfies its contract and lost nothing, the quant table
      and the trend-list matrix are exactly what their generators produce, and the gap file is current.

- **Test:** `make check-registry check-quant-catalog check-trend-list-matrix check-engine-skill-gap` (CI: `ci-unit`) and `tests/test_trend_list_matrix.py::test_trend_list_matches_the_committed_matrix`, `tests/test_hub_snapshot.py::test_the_check_reproduces_the_fixture_with_no_route`, `tests/test_registry_keys.py::test_real_vendored_registry_is_additive_against_itself`

### Requirement: An engine new to the store is shipped or decided with a dated reason

An engine named by `data/models.json` SHALL either have `skills/engines/<id>/SKILL.md` or a dated,
reasoned entry in `data/unsupported-engines.json` naming the upstream it was read from; an engine
with neither SHALL fail `make check-engine-skill-gap` until it ships a skill or the decision is
recorded.

WHEN the sync names an engine llgenie does not ship
THEN the gap report either ships it or carries its dated decision, and the check stays green.

#### Scenario: this sync adds no engine requiring a decision

Given the store moved 120 -> 120 models with no engine new to the registry
When  `make check-engine-skill-gap` runs against the re-rendered `data/engine-skill-gap.json`
Then  it reports 50 engines, 18 shipped, known-unsupported 32 and unresolved 0, so no decision
      issue is opened for this sync.

- **Test:** `make check-engine-skill-gap` (CI: `ci-unit`) and `tests/test_engine_skill_gap.py`

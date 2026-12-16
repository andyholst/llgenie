# Tasks — lane-preflight auto-render for fleet-map drift (#7167)

- [x] 1. Implemented the auto-render gate in `scripts/lane_preflight.py` (final gate; render-and-recheck on red; both rc's and the docs notice printed).
- [x] 2. Fixture tests added in `tests/test_lane_preflight.py` (healed-and-surfaced, still-red-stays-red, green-skips-the-render) — pytest rc=0, 13 passed.
- [x] 3. Live drift proven on the lane at `34ff85490`: committed drift → `check-fleet-map: rc=2` → render → `re-check): rc=0` + NOTE, gate absent from the failure list; `make fleet-map-table` twice → zero diff.
- [x] 4. Pre-push proofs measured at the final head: `make lint`, `make check-wiring`, `make check-docs`, `make check-conflict-markers`, `make check-wiki-graph` rc=0 after the wiki record + `docs/changes.d/` row + derived re-renders (`make changes-index wiki-graph wiki-index-build`), and `make openspec-validate NAME=fleet-map-preflight-render` passes.

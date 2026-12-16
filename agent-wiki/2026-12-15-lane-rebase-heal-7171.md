# lane-rebase-heal — one command from "main moved" to "gates green" (issue #7171)

Dated 2026-12-15. Landed on issue #7171 in PR #7172.

## What was verified
- `tests/test_lane_rebase.py`: five Given/When/Then fixtures over a real git repo + bare origin —
  derived-only conflict auto-resolves to main and re-renders green (zero markers), source conflict
  exits 2 naming the file with the rebase preserved, `DRY=1` mutates nothing, dirty tree refused,
  already-current lane no-ops. All five green alongside the ten `lane_preflight` fixtures
  (15 passed in 2.70s).
- `scripts/lane_rebase.py` resolves ONLY the machine-rendered set
  (`CHANGES.md`, `agent-wiki/log.md`, `docs/FLEET-SOP.md`, `agent-wiki/entities/*`,
  `data/wiki-graph*`) and continues the in-progress rebase per stop — it never restarts a rebase
  and never touches a source file.
- The two contracts a new user-facing target owes: `.PHONY` declaration (`check-wiring` refuses a
  shadowable target) and a README block (`check-docs` refuses an undocumented `##` help line).

## Key decisions
- Auto-resolve direction is always the main side, because the render stage rewrites those files
  whole from the healed tree — a hand-merge of two renders is exactly the marker-leak shape seen
  on #6346 (one of three reds that day).
- Derived-only commits that go empty after resolution are allowed to drop during the rebase; that
  is correct git behavior and the lane's source commits carry the real change.
- Render order mirrors the fleet's mandated sequence (`changes-index`, `wiki-graph`,
  `wiki-index-build`, `wiki-entity-build`, `fleet-map-table`), not alphabetical, so downstream
  index/graph artifacts see their inputs settled.

## Status
Implemented, module tests green, gates being run locally before push.

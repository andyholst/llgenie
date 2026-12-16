# lane-preflight: auto-render the fleet map when a lane drifts it

## Why
`check-fleet-map` derives the fleet map's expected counts from the checkout it runs in, so any lane that shifts make targets or agent-profile entries reddens its CI unit stage (~30 min) on a derived-table staleness that `lane-preflight` never surfaces — measured twice on 2026-12-15 (#6379 documentation-maintainer `+40`->`+38`, #6346 planner `+51`->`+55`), while the same gate was GREEN on clean main `c94e25f55`.

## What Changes
- `scripts/lane_preflight.py` runs `check-fleet-map` as its last gate. When it fails, preflight re-renders (`make fleet-map-table`) and re-checks in place: a GREEN re-check passes the gate with a visible notice that `docs/FLEET-SOP.md` was rewritten and must be committed before push; a still-red re-check fails the gate and names it.
- `make check-fleet-map` in ci-unit is unchanged — the main-side gate still reddens hand-edited tables.
- The render step is exactly the existing `make fleet-map-table`; no new targets, no new scripts.

## Impact
- `lane-preflight` becomes the only place the fleet map is self-healed; the verdict stays honest (it reports both rc's).
- Test fixture for the two-state behavior in `tests/test_lane_preflight.py`.

Closes #7167.

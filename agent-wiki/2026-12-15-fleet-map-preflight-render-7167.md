# lane-preflight auto-renders a drifted fleet map #7167, PR #7168

## What was verified against the spec

- `scripts/lane_preflight.py` gained a final fleet-map gate: `make check-fleet-map`, and on a
  non-zero return `make fleet-map-table` followed by a re-check — the gate passes only if the
  re-check exits 0; both return codes print, and a notice names `docs/FLEET-SOP.md` as
  re-rendered-until-committed (the pre-push dirty refusal forces the commit). A red that
  survives the render fails the gate and is named in the verdict. `--no-fleet-map-fix` opts out.
- Live drift proof at head `34ff85490` (the lane itself): the business-analyst row's
  entry-point column was edited to drop `make check-fleet-map` and committed —
  `check-fleet-map: rc=2 — rendering the derived table and re-checking (…#7167)` →
  `check-fleet-map (re-check): rc=0` → the NOTE printed, and the failure list carried only
  the (then legitimately red) `check-docs`/`openspec-tasks-check`, never `check-fleet-map`.
- Idempotency: `make fleet-map-table` twice → `git diff --quiet` zero diff both times.
- Module tests: `pytest tests/test_lane_preflight.py` rc=0, 13 passed — three new fixtures
  (healed-and-surfaced, still-red-stays-red, green-skips-the-render) on the existing fake-make
  harness; the six pre-existing call sites run with `fleet_map=False` so their semantics
  stay untouched.

## Key decisions

- The render is exactly the existing `make fleet-map-table`; no new target, no new script —
  the preflight only sequences check → render → re-check and reports honestly.
- The gate runs unconditionally after the FAST gates (like the memory-check step) rather than
  joining `FAST_GATES`, so the issue-bot roster stays untouched — this is a lane-side
  convenience, not a bot-gating change, and ci-unit's `check-fleet-map` keeps reddening
  hand-edited tables on main.
- The re-render is deliberately left uncommitted: the notice plus the preflight's own
  dirty refusal make the author commit derived state, matching the repo rule that derived
  artifacts are regenerated, never hand-merged.

## Current status

PR #7168 open against main; unit tier exercised locally (`pytest tests/test_lane_preflight.py` rc=0),
full battery and scope gates run on the PR's own pipeline.

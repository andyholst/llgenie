# Proposal: a HOST-STATE gate tier that cannot red the main battery

## Why
`make main-freshness` stops on `make check-engine-launchers`, which compares this machine's
`~/bin/llgenie-engine-*` scripts to the committed plan — it reads no committed repo content.
The repo has nothing to change, so a red verdict is unactionable for a lane, while a genuinely
stale host launcher silently runs an older pinned engine than the plan (#842). Issue #6577.

## What Changes
- `scripts/gate_tiers.py` gains a third tier, `HOST_STATE`, holding gates whose verdict depends
  on machine state; `check-engine-launchers` moves from `AMBIENT` to `HOST_STATE`.
- `make main-freshness` (`gate_tiers.py run`) still runs the host-state gates, but a failure there
  prints `[host-state] WARN ...` and does not set the exit code; `STRICT=1` makes them red again.
- The PR-lane sequence never includes a host-state gate; the guard (`make check-gate-tiers`)
  keeps failing RED on any roster gate classified in no tier, and now also on a stale
  host-state entry.

## Impact
- `scripts/gate_tiers.py`, its tests, the OpenSpec record. No CI workflow change: the main lane
  keeps the full roster where the launcher gate is vacuously green on a fresh checkout.

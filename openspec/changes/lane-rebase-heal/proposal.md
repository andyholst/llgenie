# Lane rebase heal

## Why
A lane with machine-rendered files goes red on every rebase, and the repair today is a hand-assembled sequence. Measured 2026-12-15: six lanes rebased as main moved twice; #7168 went derived-red twice, #6346 three times (one red was a half-resolved `--ours` that committed conflict markers), each paying its own by-hand render + gate cycle. The tax compounds because main lands ~2x/hour.

## What Changes
- Add `make lane-rebase-heal` (`scripts/lane_rebase.py`): fetch, rebase onto `origin/main`, auto-resolve conflicts ONLY in the machine-rendered set to the main side, re-render the derived roster in the mandated order, then run the fast gates.
- A conflict outside the machine-rendered set stops the heal with the rebase state preserved and the filename named — never auto-resolved.
- A dirty working tree is refused (same rule as `lane-preflight`). `DRY=1` prints the plan and mutates nothing.

## Impact
New host-side make target + script + tests; README and `.PHONY` updated. No CI behavior changes; `lane-preflight` stays unchanged.

# Tasks

- [x] Implement `scripts/lane_rebase.py` (auto-resolve derived to main, stop on source, render order, fast gates, dirty refusal, DRY)
- [x] Wire `make lane-rebase-heal` in `mk/agents.mk`, `.PHONY`, and the README target block
- [x] `tests/test_lane_rebase.py`: derived heal green, source stop with rebase preserved, DRY no-op, dirty refusal, already-current no-op (5 passed, re-run with init.defaultBranch=master to match the CI container)
- [x] `make lint`, `make check-wiring`, `make check-docs`, `make check-conflict-markers`, `make check-proc-gate`, `make check-package-layers` green; pytest module green

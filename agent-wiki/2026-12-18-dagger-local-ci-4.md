# 2026-12-18 — dagger-local-ci (issue #4, PR #5)

Landed on issue #4 (PR #5). Local CI through the Dagger seam: every `.github/workflows/*.yml` is
`.yml.bak` (Actions disabled repo-wide, all andyholst repos report enabled=false), and the
40 pipelines are inventoried into `dagger/contracts.json` and executed locally via make.

## What
- `scripts/dagger_inventory.py` — parses every `.yml.bak` read-only into the contract
  (jobs with needs/targets/permissions/publish flags, write class, scope). Publish pipelines
  (`publish-agent-image`, `engine-build`, `security-images`) are `scope: out`.
- `scripts/dagger_run.py` — executes a local pipeline's read-only jobs via make in needs order,
  writes `dagger/out/<pipeline>.log` with per-job verdicts, exits with the failing job's code.
  Refuses scoped-out pipelines (exit 2) and write-class jobs without `DAGGER_ALLOW_WRITE=1`.
- `mk/dagger.mk` — `make dagger-inventory`, `dagger-inventory-check`, `dagger-check`,
  `dagger-run RUN=<pipeline>`, `dagger-list`.
- `tests/test_dagger_inventory.py` — 8 tests (contract coverage, stale-check, publish scope,
  wiring guard, runner log + verdicts, refuse publish/unknown).
- `AGENTS.md` — new section: never publish GHCR images, never run GitHub workflows ever again;
  CI steps run locally through Dagger/make with a generated output log for PR comments.

## See
- [docs/CI/dagger-local-ci.md](docs/CI/dagger-local-ci.md)
- [docs/changes.d/2026-12-18-dagger-local-ci-4.md](docs/changes.d/2026-12-18-dagger-local-ci-4.md)

## Verified
- `make dagger-inventory-check` → current (40 pipelines)
- `make dagger-check` → all targets resolve (240 job targets)
- `tests/test_dagger_inventory.py` → 8 passed
- `make openspec-validate NAME=dagger-local-ci` → valid
- Inspired by trending-local-llms issue #1942/#1948 (dagger-inventory, read-only contract,
  wiring guard, scope: out publish pipelines).

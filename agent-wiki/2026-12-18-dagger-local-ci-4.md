# 2026-12-18 — dagger-local-ci (issue #4, PR #5)

Landed on issue #4 (PR #5). Local CI through the Dagger seam: every `.github/workflows/*.yml` is
`.yml.bak` (Actions disabled repo-wide, all andyholst repos report enabled=false), and the
40 pipelines are inventoried into `dagger/contracts.json` and executed locally via make.

## What
- `scripts/dagger_inventory.py` — parses every `.yml.bak` read-only into the contract
  (jobs with needs/targets/permissions/publish flags, write class, scope). Publish pipelines
  (`publish-agent-image`, `engine-build`, `security-images`) are `scope: out`.
- `dagger/module/src/index.ts` — TypeScript Dagger module; `make dagger-run` invokes the `dagger`
  binary (`dagger call -m dagger/module run-pipeline`) which runs a pipeline's make targets inside
  a Dagger container (debian:bookworm-slim + make + python3 + pyyaml), captures combined output
  (redirected exec + /tmp/exit.log), and returns the log text; the target redirects stdout into
  `dagger/out/<pipeline>.log` and fails on any failing job. Scoped-out publish pipelines are
  refused; write-class pipelines need `--allow-write`.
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
- `make dagger-run RUN=holds` → runs through the dagger binary; honest verdict (gh absent in container)
- `make dagger-run RUN=engine-build` → REFUSED (scoped out)
- `tests/test_dagger_inventory.py` → 8 passed
- `make openspec-validate NAME=dagger-local-ci` → valid
- Inspired by trending-local-llms issue #1942/#1948 (dagger-inventory, read-only contract,
  wiring guard, scope: out publish pipelines).

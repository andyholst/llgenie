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

## Dagger chain (2026-12-18, issue #4)

- `scripts/bootstrap_dagger.py` — installs/reuses the pinned Dagger CLI from
  `dagger/module/dagger.json` (v0.21.12): read-back, sha256 fail-closed, cache under
  `~/.cache/tools/dagger/<tag>/bin/`, prints resolved path. `make dagger-bootstrap` resolves it.
- `dagger/chains.json` — declarative chain: `inventory-check` (contract + wiring) + `unit-tests`
  (hermetic python suite, `python:3.11-bookworm` + repo requirements, no host venv).
  `dagger/module/src/index.ts` `run-chain` builds one container per stage image, appends
  `verdict=<stage> <exit-code>` per stage and a final `chain_rc=` line; stops on first non-zero.
- `make dagger-ci` — ONE make command that runs the declarative chain through the pinned
  dagger binary; redirects stdout into `dagger/out/ci.log`, fails non-zero on any non-zero
  verdict. The Makefile's `TEST_RUN` seam (nerdctl/docker) does not exist inside a Dagger
  container, so the chain runs the underlying python commands of the make targets instead.

## Verified
- `make dagger-bootstrap` → resolves the pinned dagger (host PATH reports 0.21.12 == pin; no download)
- `make dagger-inventory-check` → current (40 pipelines)
- `make dagger-check` → all targets resolve (240 job targets)
- `make dagger-run RUN=holds` → runs through the dagger binary; honest verdict (gh absent in container)
- `make dagger-run RUN=engine-build` → REFUSED (scoped out)
- `make dagger-ci` → runs the declarative chain through the dagger binary: `inventory-check` green, `unit-tests` ran the full hermetic suite (363 files, ~5900 tests) — 419 failed, 5440 passed, 13557 deselected; the failures are pre-existing main breakage (.yml.bak vacuification: workflow tests read ci.yml etc.) plus containerization artifacts (git ls-files returns 0 files inside the chain container — the worktree mounts a .git FILE pointing at an absolute gitdir). `chain_rc=1`, make exits Error 1 — the failure path works as designed. NOT green.
- `tests/test_dagger_inventory.py` → 8 passed
- `make openspec-validate NAME=dagger-local-ci` → valid
- Inspired by trending-local-llms issue #1942/#1948 (dagger-inventory, read-only contract,
  wiring guard, scope: out publish pipelines).

## Prerequisites + pinned repo context (2026-12-19, issue #4, PR #5, fixes #7)

- `scripts/bootstrap_dagger.py --doctor` — after resolving the pinned CLI, proves a container
  daemon is reachable (`docker info`); exit 2 names the missing prerequisite (no docker CLI /
  daemon down) so `dagger call` can never wedge with an opaque engine error.
- `make dagger-doctor` — that gate as a target; `make dagger-run` and `make dagger-ci` invoke
  `--doctor` and exit 2 when it fails. Verified: rc=0 on this host (docker server 29.10.1),
  rc=2 with a PATH that has no docker.
- PATH-less bootstrap verified end-to-end: `env -i PATH=/usr/bin:/bin` → downloads the pinned
  v0.21.12 release asset, sha256 fail-closed, installs under `~/.cache/tools/dagger/v0.21.12/`,
  prints the path. The host prerequisites are exactly: pinned CLI + running docker daemon.
  Go is NOT needed on the host (the CLI is a static binary; the TS SDK provisions node inside
  the engine; the engine image is pinned by the CLI version).
- Repo context (#7): `dagger/chains.json` declares `repo.url` + a git identity in `prep`;
  `make dagger-ci` passes `--repo-ref=$(git rev-parse HEAD)` and each stage container clones
  the repo inside the container and checks out that exact commit — a working `.git`, the CI
  semantics of the pushed tree (repo is public, no credentials in-container). An empty
  repoRef falls back to the mounted host directory.
- `tests/test_bootstrap_dagger.py` — 9 hermetic tests (pin is a real semver, manifest fatal,
  daemon down/no-CLI/ready, doctor exit codes, chain pins the clone, doctor is a documented
  .PHONY target). `tests/test_bootstrap_dagger.py` + `tests/test_dagger_inventory.py` → 17 passed.
- `make openspec-validate NAME=dagger-local-ci` → valid. The chain's green verdict is gated on
  issue #6 (the vacuified CI wiring debt): the host battery reproduces the chain's 373 test
  failures on `main`, so `make dagger-ci` runs faithfully, and a green chain needs #6 landed.

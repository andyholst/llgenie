# Proposal: dagger-local-ci

Issue: #4

## Why

All 40 `.github/workflows/*.yml` pipelines were renamed to `.yml.bak` (b2eb036f2) and Actions is disabled repo-wide, so no pipeline runs anywhere. The `.yml.bak` files are unexecutable documentation — nothing checks them, wires a local runner against them, or tells what they do without hand-reading the YAML. trending-local-llms (issue #1942) inventories its 12 .bak pipelines into a machine-readable contract and runs them locally through the Makefile; this change does the same for llgenie, plus a generated output log per pipeline that agents post as a PR comment to verify a PR is green.

## What Changes

- `scripts/dagger_inventory.py` — parses every `.github/workflows/*.yml.bak` (read-only) and emits `dagger/contracts.json`: per pipeline — name, triggers, jobs (name, needs, timeout-minutes, make targets), permissions, write class, `scope: local | out`. Publishing pipelines (`publish-agent-image`, `engine-build`, `security-images`) carry `scope: out` and are refused by the guard.
- `make dagger-inventory` — regenerates `dagger/contracts.json`.
- `make dagger-inventory-check` — exits 1 if the committed contract is stale vs the live .bak files.
- `make dagger-check` — exits 2 if any job named in the contract references a make target that does not exist in the live Makefile, or if a scoped-out pipeline is invoked.
- `dagger/module/src/index.ts` — the Dagger module: loads the contract, executes a pipeline's local steps inside a Dagger container (debian:bookworm-slim + make + python3 + pyyaml) via `dagger call`, captures combined output (redirected exec + exit code read back), and returns the log text. The same module gains a declarative stage chain: a `run-chain` function reads a repo-relative chain file, builds one container per declared stage image (each stage's own image, install commands and commands), executes the stages in declaration order and stops on the first non-zero command, appending one `verdict=<stage> <exit-code>` line per stage and a final `chain_rc=<exit-code>` line.
- `dagger/chains.json` — the declarative chain: `inventory-check` (contract + wiring checks) and `unit-tests` (the hermetic python suite), each with its own `python:3.11-bookworm` image and install step. The python unit tests run INSIDE the chain — the stage carries the repo's pinned requirements, so the tests execute against the same python environment a host CI stage uses, instead of the host venv.
- `scripts/bootstrap_dagger.py` — installs or reuses the pinned Dagger CLI from `dagger/module/dagger.json` (engineVersion v0.21.12): reads the version back from any on-PATH/cached install and re-reads the freshly installed binary; on mismatch/absence it downloads the release asset plus its published checksums.txt, verifies sha256 (fail-closed), and installs into `~/.cache/tools/dagger/<tag>/bin/`. Prints the resolved binary path on stdout. With `--doctor` it also proves a container daemon is reachable (`docker info`), exiting 2 with a named prerequisite when none — `dagger call` hangs with an opaque engine error when no daemon runs.
- `make dagger-bootstrap` — resolves the pinned Dagger CLI via the bootstrap script; exits 2 if it cannot be resolved.
- `make dagger-doctor` — bootstrap + daemon reachability gate (exit 2 when the daemon is missing); `make dagger-run` and `make dagger-ci` invoke `--doctor` so the prerequisite is named BEFORE a chain starts.
- `make dagger-run RUN=<pipeline>` — the local executor: invokes the pinned `dagger` binary (`dagger call -m dagger/module run-pipeline`), captures stdout into `dagger/out/<pipeline>.log`, prints per-job verdict lines, and exits non-zero on any failing job. Writes (publish/merge/comment) are never run by it.
- `make dagger-ci` — ONE make command that runs the declarative chain (`dagger/chains.json`) through the pinned dagger binary on the commit it pins (`--repo-ref=$(git rev-parse HEAD)`): each stage container clones the chain's declared `repo.url` and checks out that exact commit, so the stages see a working `.git` (a mounted host worktree's `.git` is a file pointing outside the mount — `git ls-files` returns 0 files inside the container, #7). The python unit tests run inside it. Captures stdout into `dagger/out/ci.log`, prints per-stage verdict lines, and exits non-zero on any non-zero stage verdict.
- `tests/test_dagger_inventory.py` — RED on the base tree (no contracts.json, no scripts, no targets).
- `tests/test_bootstrap_dagger.py` — pins the usable tag version (real semver, never a floating prefix), the fail-closed manifest read, the daemon check (no docker CLI / daemon down / daemon up), the doctor exit codes, and that `make dagger-ci` pins the chain to the commit it pushes with a clone-based repo context.
- `.gitignore` — adds `dagger/out/`.
- `AGENTS.md` — adds the rule: never publish GHCR images, never run GitHub workflows ever again; CI steps run locally on the host through Dagger/make with a generated output log posted as the PR comment.

## Impact

No `.yml.bak` file is edited. No image is built or published. No GitHub workflow is re-enabled. The runner is additive.

## Not covered

- The Dagger engine is verified working on this host (dagger v0.21.12, downloaded from GitHub
  releases; the engine pulls from registry.dagger.io). The container carries make + python3 + pyyaml
  only — it has no `gh` CLI and no host venv — so jobs that shell out to `gh` report an honest
  failure verdict. Mounted venv / `gh`-in-container is a separate follow-up issue.
- Re-enabling or re-adding any `schedule:` trigger.
- Merging, auto-merging, publishing or commenting — never in the local runner; a reviewer/CI gate decides merge.

# Proposal: dagger-local-ci

Issue: #4

## Why

All 40 `.github/workflows/*.yml` pipelines were renamed to `.yml.bak` (b2eb036f2) and Actions is disabled repo-wide, so no pipeline runs anywhere. The `.yml.bak` files are unexecutable documentation — nothing checks them, wires a local runner against them, or tells what they do without hand-reading the YAML. trending-local-llms (issue #1942) inventories its 12 .bak pipelines into a machine-readable contract and runs them locally through the Makefile; this change does the same for llgenie, plus a generated output log per pipeline that agents post as a PR comment to verify a PR is green.

## What Changes

- `scripts/dagger_inventory.py` — parses every `.github/workflows/*.yml.bak` (read-only) and emits `dagger/contracts.json`: per pipeline — name, triggers, jobs (name, needs, timeout-minutes, make targets), permissions, write class, `scope: local | out`. Publishing pipelines (`publish-agent-image`, `engine-build`, `security-images`) carry `scope: out` and are refused by the guard.
- `make dagger-inventory` — regenerates `dagger/contracts.json`.
- `make dagger-inventory-check` — exits 1 if the committed contract is stale vs the live .bak files.
- `make dagger-check` — exits 2 if any job named in the contract references a make target that does not exist in the live Makefile, or if a scoped-out pipeline is invoked.
- `dagger/module/src/index.ts` — the Dagger module: loads the contract, executes a pipeline's local steps inside a Dagger container (debian:bookworm-slim + make + python3 + pyyaml) via `dagger call`, captures combined output (redirected exec + exit code read back), and returns the log text.
- `make dagger-run RUN=<pipeline>` — the local executor: invokes the `dagger` binary (`dagger call -m dagger/module run-pipeline`), captures stdout into `dagger/out/<pipeline>.log`, prints per-job verdict lines, and exits non-zero on any failing job. Writes (publish/merge/comment) are never run by it.
- `tests/test_dagger_inventory.py` — RED on the base tree (no contracts.json, no scripts, no targets).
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

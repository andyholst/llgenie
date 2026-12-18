# Proposal: dagger-local-ci

Issue: #4

## Why

All 40 `.github/workflows/*.yml` pipelines were renamed to `.yml.bak` (b2eb036f2) and Actions is disabled repo-wide, so no pipeline runs anywhere. The `.yml.bak` files are unexecutable documentation — nothing checks them, wires a local runner against them, or tells what they do without hand-reading the YAML. trending-local-llms (issue #1942) inventories its 12 .bak pipelines into a machine-readable contract and runs them locally through the Makefile; this change does the same for llgenie, plus a generated output log per pipeline that agents post as a PR comment to verify a PR is green.

## What Changes

- `scripts/dagger_inventory.py` — parses every `.github/workflows/*.yml.bak` (read-only) and emits `dagger/contracts.json`: per pipeline — name, triggers, jobs (name, needs, timeout-minutes, make targets), permissions, write class, `scope: local | out`. Publishing pipelines (`publish-agent-image`, `engine-build`, `security-images`) carry `scope: out` and are refused by the guard.
- `make dagger-inventory` — regenerates `dagger/contracts.json`.
- `make dagger-inventory-check` — exits 1 if the committed contract is stale vs the live .bak files.
- `make dagger-check` — exits 2 if any job named in the contract references a make target that does not exist in the live Makefile, or if a scoped-out pipeline is invoked.
- `scripts/dagger_run.py` — loads the contract and executes a pipeline's read-only steps locally via the Makefile (one subprocess per job, in needs order), captures combined output into `dagger/out/<pipeline>.log`, prints one `verdict=` line per job, and exits with the failing job's code. Writes (publish/merge/comment) are never run by it.
- `make dagger-run RUN=<pipeline>` — the local executor; the Makefile target prints the log path and exit code.
- `tests/test_dagger_inventory.py` — RED on the base tree (no contracts.json, no scripts, no targets).
- `.gitignore` — adds `dagger/out/`.
- `AGENTS.md` — adds the rule: never publish GHCR images, never run GitHub workflows ever again; CI steps run locally on the host through Dagger/make with a generated output log posted as the PR comment.

## Impact

No `.yml.bak` file is edited. No image is built or published. No GitHub workflow is re-enabled. The runner is additive.

## Not covered

- The Dagger engine itself — dagger CLI is not installable on this host (install URL returns 404/403; issue #4 Not covered). The runner today executes steps via make; the Dagger seam (`dagger call`) slots in behind `dagger/engine.py` when the engine is available.
- Re-enabling or re-adding any `schedule:` trigger.
- Merging, auto-merging, publishing or commenting — never in the local runner; a reviewer/CI gate decides merge.

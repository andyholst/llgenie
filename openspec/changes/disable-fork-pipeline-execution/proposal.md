# disable-fork-pipeline-execution — proposal

Issue: [#1](https://github.com/andyholst/llgenie/issues/1) (implementation); related follow-up: [#2](https://github.com/andyholst/llgenie/issues/2) (forward path).

## Why

At HEAD `d10bea22b` this repository carries forty live workflows under `.github/workflows` that fire on pushes, PR events and schedules. GitHub's Actions terms meter exactly that behaviour on a free public account — 20 concurrent jobs (Free), 1,500 trigger-events/10s/repository, 500 queued runs/10s, GITHUB_TOKEN 1,000 req/h/repository, and *"usage is blocked once you use up your quota"* without a payment method — and cancellation is the documented default when a limit is hit. Artifacts and GHCR Packages additionally share one pooled storage allowance (500 MB on Free). The fork-side execution of these lanes spends those ceilings without adding review value.

## What Changes

1. **Every workflow file is renamed from `<lane>.yml` to `<lane>.yml.bak`** (git `mv` only, byte-identical content), so GitHub discovers no workflow files and starts no pipeline on push, PR-create, PR-update or schedule.
2. **The gate scripts that enumerate workflows tolerate an empty roster** — `scripts/check_workflows.py` and `scripts/check_ci_discipline.py` already glob `*.yml`; any test fixture that hard-expects a named workflow file is re-pointed to the `.bak` content or relaxed, measured by running the gates.
3. **Out-of-band (not a file change):** repository Actions access is disabled via `PATCH /repos/andyholst/llgenie/actions/permissions enabled=false` as a second belt-and-braces layer, verified by a `GET`.

## Out of scope

- Standing up an execution path for pipelines again (self-hosted runner on a different host) — tracked as its own issue: [#2](https://github.com/andyholst/llgenie/issues/2).

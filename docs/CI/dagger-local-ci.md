# Local CI via Dagger seam — `make dagger-*` targets

Owner decision 2026-12-18 (issue #4): GitHub Actions is disabled repo-wide and no
workflow file is re-enabled; no GHCR image is published. Every CI step runs locally on the
host through the Makefile, and the generated output log is posted as the PR comment.

## The targets

| Target | What it does |
|---|---|
| `make dagger-inventory` | Regenerates `dagger/contracts.json` from every `.github/workflows/*.yml.bak` (read-only) |
| `make dagger-inventory-check` | Exits 1 if the committed contract is stale vs the live `.yml.bak` files |
| `make dagger-check` | Exits 2 if any job names a make target that does not exist, or if a scoped-out (`publish`) pipeline is invoked |
| `make dagger-run RUN=<pipeline>` | Executes a local pipeline's read-only steps via `make`, writes `dagger/out/<pipeline>.log` (gitignored) with per-job verdicts, exits with the failing job's code |
| `make dagger-list` | Lists every pipeline, its scope, write class and job count |

## The contract

`dagger/contracts.json` is one machine-readable contract per pipeline: name, triggers, jobs
(name, needs, timeout-minutes, make targets, permissions, publish flag), permissions, write
class (`read-only` / `pr-write` / `issue-write` / `image-write`) and `scope` (`local` or `out`).
Publishing pipelines — `publish-agent-image`, `engine-build`, `security-images` (packages: write) —
carry `scope: out` and are refused by both the guard and the runner.

## The runner and the PR comment

`scripts/dagger_run.py` loads the contract, executes a pipeline's jobs in `needs` order (topological),
one subprocess per job, one `make <target>` per target, and captures combined output into
`dagger/out/<pipeline>.log`. Per-job verdicts print as `verdict=<pipeline>:<job> <exit-code>`.
Publish targets never execute, regardless of flags; write-class jobs (issues/PRs/comments) are
refused unless `DAGGER_ALLOW_WRITE=1` is set explicitly.

An agent posts the log as a PR comment (verdict lines + tail) to verify the PR is green — the log
is the verdict artifact; the merge decision stays with the reviewer/CI gate, which is never made
by the runner.

## Not covered

The actual Dagger engine (`dagger call`) is not installable on this host (install URL 404/403,
issue #4). The runner is Makefile-driven today; the Dagger seam slots in behind it when the
engine is available.

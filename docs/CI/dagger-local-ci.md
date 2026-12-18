# Local CI via the Dagger binary — `make dagger-*` targets

Owner decision 2026-12-18 (issue #4): GitHub Actions is disabled repo-wide and no
workflow file is re-enabled; no GHCR image is published. Every CI step runs locally on the
host THROUGH THE DAGGER BINARY, and the generated output log is posted as the PR comment.

## The targets

| Target | What it does |
|---|---|
| `make dagger-inventory` | Regenerates `dagger/contracts.json` from every `.github/workflows/*.yml.bak` (read-only) |
| `make dagger-inventory-check` | Exits 1 if the committed contract is stale vs the live `.yml.bak` files |
| `make dagger-check` | Exits 2 if any job names a make target that does not exist, or if a scoped-out (`publish`) pipeline is invoked |
| `make dagger-run RUN=<pipeline>` | Runs a pipeline through the `dagger` binary (`dagger call -m dagger/module run-pipeline`) against the repo; writes `dagger/out/<pipeline>.log` (gitignored) with per-job verdicts; exits non-zero on any failing job |
| `make dagger-list` | Lists every pipeline, its scope, write class and job count |

## The contract

`dagger/contracts.json` is one machine-readable contract per pipeline: name, triggers, jobs
(name, needs, timeout-minutes, make targets, permissions, publish flag), permissions, write
class (`read-only` / `pr-write` / `issue-write` / `image-write`) and `scope` (`local` or `out`).
Publishing pipelines — `publish-agent-image`, `engine-build`, `security-images` (packages: write) —
carry `scope: out` and are refused by both the guard and the Dagger runner.

## The Dagger runner and the PR comment

`make dagger-run` invokes the `dagger` binary against `dagger/module/` (a TypeScript Dagger module,
`make dagger-run` shells out to `dagger call`): the module loads `dagger/contracts.json`, runs each
local job's make targets inside a Dagger container (debian:bookworm-slim + make + python3 + pyyaml),
captures combined output via redirected exec (`make <target> > /tmp/out.log 2>&1; echo $? > /tmp/exit.log`),
and returns the log text, which `make` redirects into `dagger/out/<pipeline>.log`. Each job appends one
`verdict=<pipeline>:<job> <exit-code>` line, and the target exits non-zero when any job fails or the
pipeline is refused.

An agent posts the log as a PR comment (verdict lines + tail) to verify the PR is green — the log
is the verdict artifact; the merge decision stays with the reviewer/CI gate, which is never made
by the runner.

## Not covered

The Dagger engine install is verified on this host (dagger v0.21.12 from GitHub releases; the engine
pulls fine from registry.dagger.io). The runner executes make inside a container — a container without
the host's venv (`~/llama-gguf-tools/.venv`) or the `gh` CLI, so jobs that shell out to `gh` report a
honest failure verdict. A future stage can mount the host venv or pass `gh` into the container
(separately filed).

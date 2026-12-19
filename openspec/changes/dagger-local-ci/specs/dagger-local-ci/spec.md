## ADDED Requirements

### Requirement: The inventory parses every .yml.bak into a machine-readable contract

The inventory SHALL parse every `.github/workflows/*.yml.bak` (read-only) and emit `dagger/contracts.json` containing — for each pipeline — its name, its triggers, its jobs (name, needs, timeout-minutes, and the make targets each job calls), its permissions, its write class (`read-only` / `pr-write` / `issue-write` / `image-write`), and a `scope` (`local` or `out`). It MUST NOT edit a .bak file.

#### Scenario: The committed contract matches the live .bak files

- **Given** the current tree and its 40 .yml.bak files
- **When** `make dagger-inventory-check` runs
- **Then** it prints `current` and exits 0
- **Test:** tests/test_dagger_inventory.py::test_the_committed_contract_matches_the_live_baks

#### Scenario: The contract lists all 40 .yml.bak pipelines

- **Given** the current tree
- **When** the contract is loaded
- **Then** it contains every pipeline (name, jobs, make targets, scope)
- **Test:** tests/test_dagger_inventory.py::test_the_contract_covers_every_bak

### Requirement: Publishing pipelines are out of scope and refused

The contract SHALL classify `publish-agent-image`, `engine-build` and `security-images` (packages: write) as `scope: out`. `make dagger-check` SHALL fail (exit 2) when one of these is invoked.

#### Scenario: A publish pipeline is refused

- **Given** the committed contract
- **When** the guard is asked to run a scoped-out pipeline
- **Then** it exits 2 and names the pipeline
- **Test:** tests/test_dagger_inventory.py::test_the_publish_pipeline_is_out_of_scope

### Requirement: The guard refuses a job whose make target does not exist

`make dagger-check` SHALL fail (exit 2) when any job named in the contract references a make target absent from the live Makefile, naming every missing target. The guard SHALL fail loudly on the base tree.

#### Scenario: A missing make target is refused

- **Given** a contract naming a target the live Makefile does not have
- **When** the check runs
- **Then** it exits 2 and names the missing target
- **Test:** tests/test_dagger_inventory.py::test_the_wiring_guard_refuses_a_missing_target

### Requirement: The local runner runs through the dagger binary

`make dagger-run RUN=<pipeline>` SHALL invoke the `dagger` binary (`dagger call -m dagger/module run-pipeline`), which loads the contract, executes the pipeline's local steps inside a Dagger container, captures combined output (redirected exec + exit code read back), and returns the log text, which the target redirects into `dagger/out/<pipeline>.log`. It SHALL NEVER publish images, merge, or comment; it SHALL refuse a scoped-out pipeline (REFUSED text) and an unknown pipeline (REFUSED text).

#### Scenario: A local run writes the log and prints verdicts

- **Given** a pipeline with read-only make targets
- **When** `make dagger-run RUN=<pipeline>` executes
- **Then** it creates `dagger/out/<pipeline>.log` containing per-job verdicts and the combined output, and exits non-zero on a failing job
- **Test:** tests/test_dagger_inventory.py::test_the_runner_writes_the_log_and_verdicts

#### Scenario: A publish pipeline is refused by the runner

- **Given** the committed contract
- **When** `make dagger-run RUN=engine-build` is invoked
- **Then** the log carries a `REFUSED` line and the target exits non-zero
- **Test:** tests/test_dagger_inventory.py::test_the_runner_refuses_a_scoped_out_pipeline

### Requirement: The pinned Dagger CLI is installed or reused before any dagger target runs

The pinned Dagger CLI (engineVersion, `dagger/module/dagger.json`) SHALL be installed or reused by `scripts/bootstrap_dagger.py` before any dagger target invokes the binary. The bootstrap SHALL read the version back from any on-PATH or cached install and re-read the freshly installed binary; on a mismatch or absence it SHALL download the release asset plus the release's own checksums.txt, verify sha256 (fail-closed — a verification failure aborts the install), extract the `dagger` executable into `~/.cache/tools/dagger/<tag>/bin/`, and print the resolved path on stdout. `make dagger-bootstrap` SHALL resolve the pinned binary via the bootstrap script and exit non-zero if it cannot be resolved.

#### Scenario: A missing or mismatched dagger binary is installed

- **Given** a pinned engineVersion and no exact-match dagger on the system PATH or in the cache
- **When** `make dagger-bootstrap` runs
- **Then** the script downloads the release asset, verifies sha256 against the release checksums.txt, installs the binary under `~/.cache/tools/dagger/<tag>/bin/`, re-reads its version, and prints the resolved path on stdout
- **Test:** make dagger-bootstrap + make dagger-ci (both resolve the binary via the bootstrap script)

#### Scenario: An exact-match dagger binary is reused without a download

- **Given** a dagger binary reporting the pinned version on the system PATH
- **When** `make dagger-bootstrap` runs
- **Then** it reuses that binary (read-back verified) and exits 0 without downloading
- **Test:** make dagger-bootstrap (host PATH reports 0.21.12 == pin)

### Requirement: The declarative stage chain runs inside the dagger binary

`make dagger-ci` SHALL run the chain declared in `dagger/chains.json` through the pinned dagger binary (`dagger call -m dagger/module run-chain --chain-arg=dagger/chains.json --directory-arg=. --repo-ref=$(git rev-parse HEAD)`): one container per stage image, install commands then commands per stage, stages in declaration order, the first non-zero command stopping its stage and the chain. Each stage SHALL append one `verdict=<stage> <exit-code>` line to the log, and the module SHALL append a final `chain_rc=<exit-code>` line. The target SHALL redirect stdout into `dagger/out/ci.log`, print the log, and exit non-zero on any non-zero stage verdict or non-zero chain_rc. The python unit tests stage SHALL run the hermetic unit suite inside the container with the repo's pinned requirements — no host venv, no nerdctl/docker seam — so the tests execute against the same python environment a host CI stage uses.

#### Scenario: A green chain writes the log with per-stage verdicts and chain_rc=0

- **Given** a healthy checkout on this host
- **When** `make dagger-ci` runs
- **Then** it creates `dagger/out/ci.log` containing per-stage `verdict=<stage> 0` lines, a `chain_rc=0` line, and exits 0
- **Test:** make dagger-ci (background verification — see tasks.md)

#### Scenario: A failing stage stops the chain and fails the target

- **Given** a stage whose command exits non-zero
- **When** the chain runs
- **Then** the failing stage appends `verdict=<stage> <exit-code>` (non-zero), later stages do not run, the final `chain_rc=<exit-code>` line is non-zero, and `make dagger-ci` exits non-zero
- **Test:** the chain's own fail path (first non-zero stage breaks the loop and sets chain_rc)

### Requirement: The bootstrap proves the prerequisites before a chain can start

`scripts/bootstrap_dagger.py --doctor` SHALL, after resolving the pinned CLI, prove a container daemon is reachable (`docker info`) and exit 2 naming the missing prerequisite when none is — `dagger call` hangs with an opaque engine error when no daemon runs. `make dagger-doctor` SHALL run that gate, and `make dagger-run` and `make dagger-ci` SHALL invoke `--doctor` and exit 2 when it fails. `make dagger-ci` SHALL pin the chain to the commit `git rev-parse HEAD` names via `--repo-ref`, and each stage container SHALL clone the chain's declared `repo.url` and check out exactly that commit, so the stages see a working `.git` (a mounted host worktree's `.git` is a file pointing outside the mount — `git ls-files` returns 0 files inside the container, #7). An empty repoRef falls back to the mounted directory.

#### Scenario: No docker CLI is named, not wedged

- **Given** a PATH with no docker CLI
- **When** the bootstrap runs with `--doctor`
- **Then** it exits 2 and stderr names the missing container daemon
- **Test:** tests/test_bootstrap_dagger.py::test_daemon_check_fails_loudly_when_no_docker_cli

#### Scenario: A daemon that is down is named

- **Given** a docker CLI whose daemon does not answer
- **When** the bootstrap runs with `--doctor`
- **Then** it exits 2 with the `docker info` failure quoted
- **Test:** tests/test_bootstrap_dagger.py::test_daemon_check_fails_when_the_daemon_is_down

#### Scenario: A ready host prints the pinned binary

- **Given** the pinned CLI resolved and a reachable daemon
- **When** the bootstrap runs with `--doctor`
- **Then** it exits 0 and stdout is the resolved binary path
- **Test:** tests/test_bootstrap_dagger.py::test_doctor_prints_the_pinned_binary_path_when_ready

#### Scenario: The chain pins its repo context to the pushed commit

- **Given** `dagger/chains.json` declaring `repo.url` and a git identity in `prep`
- **When** `make dagger-ci` runs
- **Then** the module clones `repo.url` inside each stage container and checks out the commit `git rev-parse HEAD` names, and the clone gets the declared git identity
- **Test:** tests/test_bootstrap_dagger.py::test_the_chain_declares_a_pinned_repo_context

#### Scenario: The pin is a usable tag version

- **Given** `dagger/module/dagger.json`
- **When** the bootstrap reads the pin
- **Then** it is a full semver tag (the manifest's `engineVersion` minus the `v`), never a floating prefix, and a missing manifest is fatal
- **Test:** tests/test_bootstrap_dagger.py::test_the_pin_is_a_usable_tag_version_not_latest

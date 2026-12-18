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

### Requirement: The local runner generates a log file for the PR comment

`scripts/dagger_run.py` SHALL load the contract, execute a pipeline's local steps locally via the Makefile, capture combined output into `dagger/out/<pipeline>.log`, print one `verdict=<pipeline>:<job> <exit-code>` line per job, and exit with the failing job's code. It SHALL NEVER publish images, merge, or comment; it SHALL refuse a scoped-out pipeline (exit 2) and an unknown pipeline (exit 2).

#### Scenario: A local run writes the log and prints verdicts

- **Given** a pipeline with read-only make targets
- **When** `make dagger-run RUN=<pipeline>` executes
- **Then** it creates `dagger/out/<pipeline>.log` containing per-job verdicts and the combined output, and prints the log path
- **Test:** tests/test_dagger_inventory.py::test_the_runner_writes_the_log_and_verdicts

#### Scenario: A publish pipeline is refused by the runner

- **Given** the committed contract
- **When** the runner is asked to run `engine-build`
- **Then** it exits 2 and names the pipeline
- **Test:** tests/test_dagger_inventory.py::test_the_runner_refuses_a_scoped_out_pipeline

# pipeline-execution-gating — spec delta

## ADDED Requirements

### Requirement: the discovered workflow roster is empty

`.github/workflows` MUST contain no file ending in `.yml` or `.yaml` at its top level; every former workflow file exists instead as `<name>.yml.bak` with byte-identical content (rename-only), so GitHub discovers zero workflows and starts zero pipeline runs from repository events or schedules.

#### Scenario: rename-only, zero discoverable workflows

- **Given** a checkout of `main` carrying this change
- **When** `find .github/workflows -maxdepth 1 \( -name '*.yml' -o -name '*.yaml' \)` runs
- **Then** the output is empty, and `find .github/workflows -maxdepth 1 -name '*.yml.bak' | wc -l` is 40
- **And** the merge commit's diff is rename-only (no content lines changed)
- **Test:** `tests/test_workflow_roster_disabled.py` asserts both counts and the rename-only invariant against git history

### Requirement: the workflow gates pass on an empty roster

The gates that enumerate workflow files (`make check-workflows`, `make check-ci-discipline`) MUST exit 0 when `.github/workflows` carries no `*.yml` files, and no unit test may hard-expect a named `.yml` workflow to exist — fixtures that need workflow content read the `.bak` files.

#### Scenario: gates stay green with zero workflows

- **Given** the renamed tree
- **When** `make check-workflows` and `make check-ci-discipline` run
- **Then** both exit 0
- **Test:** the unit battery exercises the gate scripts against the empty roster

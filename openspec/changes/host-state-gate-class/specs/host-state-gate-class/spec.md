# host-state-gate-class

## ADDED Requirements

### Requirement: machine-state gates are a named tier and cannot red the main battery
A gate whose verdict depends on machine state rather than committed repo content SHALL be
classified `HOST_STATE` in `scripts/gate_tiers.py`, and `make main-freshness` SHALL report its
failure as a WARN without setting the exit code, except when `STRICT=1`.

#### Scenario: stale host launchers warn, the battery exits zero
- **WHEN** `make main-freshness` runs a `HOST_STATE` gate that fails and every other ambient gate is green
- **THEN** a line matching `[host-state] WARN` is printed and the exit code is 0

#### Scenario: STRICT makes the same drift red
- **WHEN** the same battery runs with `STRICT=1`
- **THEN** the host-state gate's non-zero code fails the battery

#### Scenario: every roster gate must still name one tier
- **WHEN** a gate appears in the `ci-unit` roster but in no tier (`PR_LOCAL`, `AMBIENT`, `HOST_STATE`)
- **THEN** `make check-gate-tiers` fails with an `UNCLASSIFIED` finding

## MODIFIED Requirements

### Requirement: the launcher gate is ambient no more
The `check-engine-launchers` gate SHALL no longer be classified `AMBIENT`; it is `HOST_STATE`,
and the PR-lane sequence excludes it regardless of the lane's diff.

#### Scenario: a lane that edits nothing still omits the launcher gate
- **WHEN** the pr tier is computed for a diff that touches no file
- **THEN** `make check-engine-launchers` is not in the sequence

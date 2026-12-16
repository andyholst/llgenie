## ADDED Requirements

### Requirement: lane-preflight auto-renders a drifted fleet map
`make lane-preflight` SHALL run `check-fleet-map` as its final gate; when that check exits non-zero it SHALL run `make fleet-map-table` and re-run `check-fleet-map`, passing the gate if and only if the re-check exits zero, and it SHALL print both return codes and a notice naming `docs/FLEET-SOP.md` as rewritten-until-committed.

#### Scenario: drifted table is healed and surfaced
- **GIVEN** a lane tree whose committed fleet map disagrees with its tree (first `check-fleet-map` rc!=0) and a renderable table
- **WHEN** `make lane-preflight` runs
- **THEN** the run renders the table, the re-check exits 0, the verdict prints OK, and the notice naming `docs/FLEET-SOP.md` appears

#### Scenario: a genuinely red map stays red
- **GIVEN** a tree where `check-fleet-map` fails even after `make fleet-map-table`
- **WHEN** `make lane-preflight` runs
- **THEN** the preflight exits 1 and names `check-fleet-map` in the failure list

#### Scenario: the ci-unit gate is untouched
- **GIVEN** a hand-edited `docs/FLEET-SOP.md` with no preflight run in between
- **WHEN** `make check-fleet-map` runs
- **THEN** it exits non-zero (the fleet map gate keeps catching drift on main)

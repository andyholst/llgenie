## ADDED Requirements

### Requirement: machine-rendered conflicts auto-resolve and re-render
`make lane-rebase-heal` SHALL auto-resolve conflicts only in machine-rendered files (CHANGES.md, agent-wiki/log.md, docs/FLEET-SOP.md, agent-wiki/entities/*, data/wiki-graph*) to the origin/main side, then regenerate the derived roster (`changes-index`, `wiki-graph`, `wiki-index-build`, `wiki-entity-build`, `fleet-map-table`) in that order, and exit red if any render or fast gate fails.

#### Scenario: derived-only conflict heals green
- GIVEN a lane whose commit touches CHANGES.md and origin/main moved the same file
- WHEN `make lane-rebase-heal` runs
- THEN the conflict is resolved to the main side, CHANGES.md carries the fresh render, the tree contains no conflict markers, and all fast gates report rc=0

#### Scenario: source conflict stops with the filename
- GIVEN a lane conflicting with origin/main in README.md
- WHEN `make lane-rebase-heal` runs
- THEN the heal exits 2 naming README.md and the rebase remains in progress

### Requirement: safety rails
`make lane-rebase-heal` SHALL refuse to run on a dirty working tree and SHALL print a plan without mutation when `DRY=1`.

#### Scenario: dry run mutates nothing
- GIVEN a lane behind origin/main
- WHEN `make lane-rebase-heal DRY=1` runs
- THEN the plan is printed and HEAD, the working tree, and the rebase state are unchanged

# docs-graph Specification (delta)

## ADDED Requirements

### Requirement: a sparse reference document is a tracked, ratcheted state
A document under `docs/` (the root map excepted) with fewer than two inbound markdown links
from other documents is sparse. The committed baseline `data/docs-graph-baseline.json`
records the sparse set; `make check-docs-links` fails RED when a document falls below the
floor, and fails RED when the tree improved (a previously sparse page gained links) until
the same lane refreshes the baseline with `make docs-graph-baseline`.

#### Scenario: a page falling below the floor is red
- **Given** a baseline recording only `B.md` as sparse
- **When** `A.md` loses its second inbound link and the check runs
- **Then** it fails RED naming `A.md` as newly sparse (issue #6492)

#### Scenario: improvement demands the refresh in the same lane
- **Given** a baseline recording `B.md` as sparse
- **When** `B.md` gains its second inbound link and the check runs
- **Then** it fails RED naming `make docs-graph-baseline`
- **And** it passes green after that refresh

#### Scenario: the report prints the sparse census
- **Given** the real docs/ tree
- **When** `make docs-links-report` runs
- **Then** it prints the sparse set with the per-document inbound counts and the baseline's
  held count (issue #6492)

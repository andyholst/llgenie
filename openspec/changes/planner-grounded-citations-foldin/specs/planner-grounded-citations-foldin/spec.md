# planner-grounded-citations-foldin

## ADDED Requirements

### Requirement: the tree carries the planner's live rulebook
For every `check-agent-profiles` finding where the live side is the newer authority, the tree copy
under `agents/llgenie-planner/` SHALL match the live content, and after
`make sync-agent-profile PROFILE=llgenie-planner` the gate SHALL exit 0.

#### Scenario: folded profile passes the gate
- **WHEN** `make check-agent-profiles` runs after the fold and the profile sync
- **THEN** it exits zero with no llgenie-planner findings

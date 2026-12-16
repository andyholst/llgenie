## MODIFIED Requirements

### Requirement: PR-gate recorded shas are provenance, never predicates

The PR gates MUST NOT fail a pull request because a commit sha or patch-id recorded at creation
time no longer matches the live head or base. The gates MUST still enforce the creation-time
presence and format of those recorded lines, and MUST still reject a cited token that is not a
resolvable commit object in the clone (fabrication), so provenance stays honest while staleness
stays harmless.

#### Scenario: a rebased PR keeps its recorded sha green

- GIVEN a bot PR whose `AGENTS:` line cites the origin/main commit the rulebook was measured at,
- WHEN the lane rebases onto a moved `origin/main` so the cited sha is no longer an ancestor of
  the head,
- THEN `check-pr-agents-line` MUST exit 0 provided the line is present, well-formed and cites a
  real commit object,
- AND no finding about ancestry or `BASE`↔`AGENTS` identity MAY be raised.

#### Scenario: a forged sha still fails

- GIVEN a bot PR body whose `AGENTS:` (or `BASE:`) line names a hex token that resolves to no
  commit object in the clone,
- WHEN the hygiene gate runs,
- THEN the gate MUST fail with the existing not-a-commit finding.

#### Scenario: a proof bound to an older patch-id stays ticked

- GIVEN an acceptance tick whose `(proven: …)` clause binds `at patch <id>` for the change as it
  was measured,
- WHEN the lane rebases so the live patch-id differs from the bound patch-id,
- THEN `check-pr-acceptance` MUST NOT raise `tick-stale-head-unflagged` and MUST NOT block the PR.

#### Scenario: a missing or malformed recorded line still fails

- GIVEN a bot PR body with no `AGENTS:` line, a malformed `BASE:` line, or no `BASE:` line,
- WHEN the hygiene gate runs,
- THEN the gate MUST fail with the existing presence/format findings.

## REMOVED Requirements

### Requirement: Patch-id currency blocks a proof tick at a different live head

**Reason**: #7038 — the recorded binding is historical provenance; the acceptance signal is the
green CI run plus passing tests (#6677). The `tick-stale-head-unflagged` finding and its
feeders (`_patch_currency_stale`, `_patch_bound_ids`, `_proven_head_current`, `PATCH_BOUND`,
`_bound_proof_heads`) are removed.

**Migration**: nothing to do. Recorded `at patch <id>` tokens remain in bodies as provenance; no
body needs restamping to stay mergeable.

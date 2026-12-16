## ADDED Requirements

### Requirement: A BLOCKED deferral names its required contexts
When the auto-merge lane defers a PR with `mergeStateStatus is BLOCKED`, the deferral line SHALL enumerate every required status-check context of the default branch with the head's latest attempt verdict (conclusion when completed, status when in flight, MISSING when never reported), and SHALL call out every context not green.

#### Scenario: a failing latest attempt is named
- **GIVEN** required contexts `guard` and `ci-verdict` and a head whose newest `guard` attempt is `failure` while `ci-verdict` is `in_progress`
- **WHEN** the merge lane prints the BLOCKED deferral
- **THEN** the line names `guard=failure` and `ci-verdict=in_progress`, calls them out as not green, and lists no other check

#### Scenario: all-required-green says so explicitly
- **GIVEN** every required context green at the head and `mergeStateStatus: BLOCKED`
- **WHEN** the merge lane prints the BLOCKED deferral
- **THEN** the line states every context is `success` and names the re-poll of the next sweep as the remedy

#### Scenario: a non-BLOCKED deferral reads no ruleset
- **GIVEN** a PR deferred with `mergeStateStatus is BEHIND`
- **WHEN** the deferral prints
- **THEN** no ruleset or protection read happens and the reason reads exactly as before

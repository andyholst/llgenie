## ADDED Requirements

### Requirement: The engine-bump rebase lane re-stamps the PR body after every successful push

`make engine-bump-rebase` SHALL, after each successful rebase-and-push of an open
`chore/engine-bump-*` PR, re-stamp the live body's `AGENTS:`/`BASE:` pair through
`bot_preflight.stamp_body`, measured at `git merge-base origin/main <new-head>` — a
main-reachable commit that stays reachable through any further force-push on the branch — and
write the result only through the guarded body-write seam (`pr_body_write`) (issue #7288). A
stamp that the authority refuses, or a write the guarded seam refuses, SHALL be logged and
counted in the tally but SHALL NOT undo the rebase that already landed.

#### Scenario: A rebased bump PR's provenance pair survives the force-push

- **GIVEN** an open bump PR whose body cites an `AGENTS:` sha that the upcoming force-push will
  make unreachable in a fresh clone (the measured run 49837129901 shape)
- **WHEN** the daily `make engine-bump-rebase` rebases and pushes it
- **THEN** the body's `AGENTS:`/`BASE:` pair is rewritten with the merge-base sha that resolves
  as a commit in a fresh clone of the repository

#### Scenario: A refused re-stamp never rolls back a landed rebase

- **GIVEN** a bump PR whose rebase push succeeded but whose guarded body-write seam refuses the
  re-stamp write
- **WHEN** the rebase lane tallies the run
- **THEN** the PR counts as rebased, the restamp is counted `unrestamped` with the refusal logged,
  and the lane's exit code stays 0

#### Scenario: A PR that is not behind main is never re-stamped

- **GIVEN** an open bump PR already at or ahead of `origin/main`
- **WHEN** the rebase lane runs
- **THEN** the PR is skipped and its body is left byte-identical

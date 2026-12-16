# Proposal: honest status line for the ruleset apply (#7187)

## Why

The owner-authorized apply of ruleset 24862727 printed `PUT 24862727 HTTP 0`
(2026-12-16) on a PUT that had succeeded — `_apply` printed the `gh` **exit code**
labelled as an HTTP status (`scripts/check_main_ruleset.py:190`). The single most
sensitive write in the repo reported a fake status; an operator could read success as
failure (or vice versa).

## What Changes

- `_apply`'s success line names the platform's own response: parse the PUT body's `rules`
  list and print `PUT <id> OK (HTTP 2xx) - live rules now [types]`; on an unparseable
  response fall back to a verify-with-`gh api` instruction, never a numeric status we
  did not observe.
- Two hermetic tests drive the apply against a stubbed `_gh_api`: the success line must
  contain the rule kinds and must not contain `HTTP 0`; a non-zero exit raises
  `RuntimeError` naming the code.

## Impact

Dry-run path unchanged. No behavior change to the PUT body itself.

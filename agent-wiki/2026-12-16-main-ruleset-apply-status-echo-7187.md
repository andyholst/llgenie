# Ruleset apply echoes the platform response, not the shell exit code (#7187, PR #7189)

## What was verified against the spec

- `scripts/check_main_ruleset.py::_apply` now parses the PUT response's `rules` list and
  prints `PUT <id> OK (HTTP 2xx) - live rules now [types]`; the old line printed the
  shell exit code as `HTTP 0` on a **successful** owner apply of ruleset 24862727.
- `tests/test_check_main_ruleset.py` gained two stubbed-`_gh_api` tests (success echoes
  rule kinds and never `HTTP 0`; non-zero exit raises `RuntimeError` naming it):
  13 passed in the module.

## Key decisions

- Report only what the platform said: parse the response body, fall back to a verify
  command — never synthesize an HTTP number we did not observe.

## Current status

- OpenSpec change `main-ruleset-apply-status-echo` validates; PR-body battery proof
  pending at the pushed head.

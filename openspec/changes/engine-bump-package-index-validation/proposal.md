# Engine-bump: validate the pin against the package index before writing anything

## Why

The bump lane ranked `litert`'s candidates by upstream **git tags** and baked
`litert-lm==0.20.2` into the frozen params — but PyPI has no `litert-lm` 0.20.2, so the image
build dies at the install step (`we can conclude that your requirements are unsatisfiable`,
run 49450986014). PR #7143 can never build. Whenever upstream cuts a tag the package index has
not published (release cut, publish lag, withheld wheel), the lane opens a PR whose image can
never build, burns the serialized GHCR publish group behind it, and holds the fleet's freshness
pipeline on a pin the index cannot satisfy (issue #7155).

## What Changes

- The bump producer resolves each candidate tag against the engine's real **package index**
  before it writes any file: a pip-installed engine's candidate is accepted only when the
  package index actually publishes that version (same normalization `generate-engine-params`
  uses — `str(version).lstrip("v")`, `scripts/engine_skills.py:render_variant`).
- Ranking selects the **newest installable** tag newer than the pin, not merely the newest tag;
  every refused tag prints a loud verdict line naming the package and the missing version
  (the shape a hold already prints, `data/engine-pin-holds.json`).
- A plan row with status `unsatisfiable pin` carries the refused tags; `make engine-bump ENGINE=<id>`
  stops with that verdict (red), `make engine-bump-daily` prints it and skips the engine without
  bumping it. No Dockerfile, param or skill file is written for a refused pin.
- A unit test drives the refusal through a **fake index (no network)** and reddens CI if the
  validation is dropped or the fail-open branch is inverted silently.
- An unreachable package index fails **open** with a loud warning (a transient outage must not
  silently stop the fleet's freshness), recorded as a design decision.

## Impact

- Affected capability: `engine-bump` (pin derivation ranking).
- Affected code: `scripts/engine_bump.py` (candidate seam + plan + bump verdict),
  `tests/test_engine_bump_index_validation.py` (new).
- Affected lanes: #7143 closes with the unsatisfiable-pin verdict — main stays at the
  installable `v0.20.1`; the next bump takes 0.20.2 once PyPI publishes it.

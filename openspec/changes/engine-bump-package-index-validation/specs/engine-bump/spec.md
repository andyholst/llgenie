# engine-bump

## ADDED Requirements

### Requirement: a pip-installed engine's pin is validated against the package index before any file is written

The bump producer MUST resolve a candidate tag against the package index the engine's install
step actually reads (PyPI for a `=={version}` pip install) and MUST NOT write a Dockerfile,
params file or skill edit for a version that index does not publish. The package version is
normalized exactly as `scripts/engine_skills.py::render_variant` does —
`str(version).lstrip("v")` — so the validation and the rendered params can never disagree.

#### Scenario: the unsatisfiable tag is refused and nothing is written

- **Given** an engine whose skill installs `litert-lm=={version}` at tag `v0.20.1`
- **And** the package index has 0.20.1 but no 0.20.2
- **When** the plan runs for that engine
- **Then** the lane prints a refusal naming the package and the missing version
- **And** the plan row carries status `unsatisfiable pin` and no `new_ref`
- **And** no Dockerfile, params or skill file is written
- **Test:** `tests/test_engine_bump_index_validation.py::test_unsatisfiable_tag_is_refused_and_nothing_is_written`

#### Scenario: ranking selects the newest INSTALLABLE tag, not the newest tag

- **Given** upstream tags `v0.20.0`, `v0.20.1`, `v0.20.2` and an index missing only 0.20.2
- **When** the plan runs for that engine at `v0.19.0`
- **Then** the bump candidate is `v0.20.1` and `v0.20.2` is reported as refused
- **Test:** `tests/test_engine_bump_index_validation.py::test_ranking_picks_the_newest_installable_tag`

#### Scenario: a non-pip engine is untouched by the validation

- **Given** an engine whose skill has no `pip install …=={version}` step
- **When** the plan runs
- **Then** the candidate is the newest stable tag as before and the index is never consulted
- **Test:** `tests/test_engine_bump_index_validation.py::test_a_non_pip_engine_never_touches_the_index`

### Requirement: the refusal is a loud verdict, and an unreachable index fails open

A refused pin MUST print a verdict line naming the engine, the tag, the package and the missing
index version (the shape the pin holds already print), and `make engine-bump ENGINE=<id>` MUST
stop with that verdict. An index the lane cannot reach MUST fail **open** — validation skipped
with a loud warning — because a transient index outage must not silently stop the fleet's
freshness pipeline.

#### Scenario: manual bump stops with the unsatisfiable verdict

- **Given** a plan whose row for the engine has status `unsatisfiable pin`
- **When** `bump()` runs for that engine
- **Then** it raises with a message naming the package and the refused tags
- **Test:** `tests/test_engine_bump_index_validation.py::test_bump_stops_with_the_unsatisfiable_verdict`

#### Scenario: an unreachable index fails open, loudly

- **Given** the package-index fetcher raises
- **When** the plan runs for a pip engine
- **Then** a warning is printed naming the package
- **And** the candidate is the newest stable tag (validation skipped)
- **Test:** `tests/test_engine_bump_index_validation.py::test_unreachable_index_fails_open_with_a_warning`

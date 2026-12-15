# 2026-12-15 — the bump producer now refuses pins the package index cannot install (#7155)

## What was verified

- Cause: `engine-bump` ranked `litert` by upstream **git tags** and opened PR
  https://github.com/asimov-agent/llgenie/pull/7143 with `litert-lm==0.20.2` — PyPI never
  published 0.20.2, so the image build dies at the install step
  (`uv pip install --system --break-system-packages litert-lm==0.20.2` →
  `requirements are unsatisfiable`, run `49450986014`). The runtime artifact is the package
  index; the tag is only a wish.
- Fix: `scripts/engine_bump.py` gained the package-index seam — `_pip_package(skill)` reads
  the skill's `=={version}` pip install step, `index_versions(pkg)` lists what PyPI publishes
  (injectable fetcher), and `plan()` now walks the tags **newest-first and stops at the newest
  installable one**, printing one refusal verdict per refused tag. A tag with nothing
  installable above the pin yields a `status: unsatisfiable pin` row before any Dockerfile,
  params or skill file is written; `bump()` stops with the verdict, `bump_daily()` prints and
  skips it. The version normalization is `str(version).lstrip("v")` — the same one
  `scripts/engine_skills.py::render_variant` uses to render the params, so the check and the
  params cannot disagree.

## Decisions

- An unreachable package index **fails open** with a loud warning: a transient index outage
  must not silently stop the fleet's freshness, and a day-late index publish is a smaller
  failure than a dead bump lane. This is a deliberate, recorded choice, not an accident.
- `_resolve_tag` keeps its exact signature/behavior on top of the extracted
  `_tag_candidates`; the hold semantics (see
  [2026-12-09-engine-bump-pin-hold-6546](2026-12-09-engine-bump-pin-hold-6546.md)) are
  unchanged and `tests/test_engine_pins_hold.py` stays green.
- In-flight #7143 closes with the unsatisfiable-pin verdict rather than a retarget to
  `v0.20.1` — that is already the pin `main` carries
  ([2026-11-02-litert-bump](2026-11-02-litert-bump.md) is the family's bump history; the next
  bump takes 0.20.2 the day PyPI publishes it).

## Status

- Implementation + `tests/test_engine_bump_index_validation.py` (6 hermetic cases, fake index,
  no network) verified locally at the head; lane ships against issue #7155.

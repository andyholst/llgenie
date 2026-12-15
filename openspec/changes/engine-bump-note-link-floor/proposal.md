# Engine-bump: the bump note carries onward wiki links from the template

## Why

The bump lane renders its per-bump `agent-wiki/<date>-<engine>-bump.md` note with **zero links
to other agent-wiki pages** (`scripts/engine_bump.py::_write_companion_notes` — issue text cites
line 681 of the older revision). Since the link-density ratchet landed (`make check-wiki-graph`,
issue #6391, commit `59e0c4f2e`), every such note counts as a sparse page and every engine-bump
PR fails `check-wiki-graph` with `link-density: ... the tree has N+1` — all eight open lanes
#7143–#7150 were red on exactly this (issue #7153). Each lane then needs hand-added links before
its graph gate can pass: the producer's output is guaranteed-red by the repo's own rule.

## What Changes

- `_write_companion_notes` gains `_onward_links(skill_id, exclude)`: the rendered note names
  **at least two onward links** to agent-wiki pages — first this engine's own previous bump
  records (newest first), padded with other engines' bump records, then with the newest
  other agent-wiki records — whichever targets exist at render time.
- The template's "Where this fits" section renders those links, so a future bump PR passes
  `make check-wiki-graph` untouched.
- A unit-level test renders the template into a tmp tree and asserts the 2-link floor, so any
  regression that drops the links reddens CI.

## Impact

- Affected capability: `engine-bump` (companion-note rendering).
- Affected code: `scripts/engine_bump.py`, `tests/test_engine_bump_companions.py`.
- Open lanes: #7143–#7150 stay as-is — their re-based lanes already carry re-rendered baselines;
  the producer fix stops the recurrence (future bumps need no hand surgery).

# 2026-12-15 — the bump note carries its onward links from the template (#7153)

## What was verified

- Cause: the bump companion template `scripts/engine_bump.py::_write_companion_notes`
  rendered zero links to other agent-wiki pages. Since the link-density ratchet landed — see
  [2026-12-07-wiki-link-density-6196](2026-12-07-wiki-link-density-6196.md) — every bump note
  counted as a sparse page and every engine-bump PR failed `make check-wiki-graph`
  (`link-density: ... the tree has N+1`); all eight lanes #7143–#7150 were red on exactly this
  (issue #7153). Each lane needed hand-added links before its graph gate could pass.
- Fix: `_onward_links(skill_id, exclude)` picks two existing pages **at render time** — the
  engine's own bump records newest-first, padded with sibling engines' bump records, then the
  newest other agent-wiki records — and `_write_companion_notes` renders them under
  "Where this fits". A fresh bump PR passes the graph gate untouched.
- Tests: `tests/test_engine_bump_companions.py::test_the_bump_note_carries_two_onward_wiki_links`
  (own history preferred, self never linked) and
  `::test_a_history_less_engine_is_padded_to_the_floor` (sibling padding), both hermetic on a
  tmp tree; dropping the links reddens the pair. The prior bump shape is the
  [2026-12-07-llama.cpp-bump](2026-12-07-llama.cpp-bump.md) family.

## Decisions

- Open lanes #7143–#7150 were not re-surgered for links beyond what their rebases already
  carried; the producer fix stops the recurrence at the template, where the #7153 goal lives.
- Padding past bump records is acceptable: the graph floor counts links to agent-wiki pages,
  and a newest-other-record link is honest context for a first-time engine.

## Status

- `pytest tests/test_engine_bump_companions.py tests/test_engine_bump.py -q` → 91 passed;
  OpenSpec change `engine-bump-note-link-floor` validates; lane ships against issue #7153.

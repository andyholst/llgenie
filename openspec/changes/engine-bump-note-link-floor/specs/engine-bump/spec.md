# engine-bump

## ADDED Requirements

### Requirement: the bump note template carries at least two onward agent-wiki links

The bump companion-note template (`scripts/engine_bump.py::_write_companion_notes`) MUST render
a note that links at least two existing agent-wiki pages: the engine's own previous bump
records first (newest first), then other engines' bump records, then the newest other
agent-wiki records — whichever targets exist at render time — so a fresh bump PR never adds a
page below the 2-link floor (`make check-wiki-graph`, issue #6391).

#### Scenario: the engine's own bump history is linked first

- **Given** a tmp tree whose `agent-wiki/` holds `2026-12-01-llama.cpp-bump.md` and `2026-12-02-vllm-bump.md`
- **When** the bump lane writes the companion note for `llama.cpp`
- **Then** the note carries at least two markdown links to agent-wiki pages
- **And** the engine's own previous bump record is one of them
- **Test:** `tests/test_engine_bump_companions.py::test_the_bump_note_carries_two_onward_wiki_links`

#### Scenario: a first-time engine is padded to the floor

- **Given** a tmp tree whose `agent-wiki/` holds bump records only for OTHER engines
- **When** the bump lane writes the companion note for an engine with no history
- **Then** the note still carries at least two agent-wiki links
- **Test:** `tests/test_engine_bump_companions.py::test_a_history_less_engine_is_padded_to_the_floor`

#### Scenario: a regression that drops the links reddens CI

- **Given** the template's rendered note
- **When** the floor assertion runs
- **Then** fewer than two agent-wiki links fail the test
- **Test:** both tests above assert `len(links) >= 2` on the rendered text

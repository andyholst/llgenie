## Tasks

- [x] Point the work item at its GitHub issue (#7153) as the goal of record
- [x] Add `_onward_links(skill_id, exclude)` to `scripts/engine_bump.py`: engine's own bump records newest-first, then sibling bump records, then newest other agent-wiki pages, capped at two, never the note itself
- [x] Render a "Where this fits" section with those two links in `_write_companion_notes`
- [x] Cover the floor in `tests/test_engine_bump_companions.py`: own-history-first and history-less padding, both asserting `>= 2` agent-wiki links on the rendered note (tmp tree, no network)
- [x] Record the lane in `agent-wiki/` and `docs/changes.d/`, then regenerate the derived corpus
- [x] Verify every gate locally at the head before pushing: `make -s lint check-docs check-wiring check-wiki-graph check-conflict-markers` and `~/llama-gguf-tools/.venv/bin/python3 -m pytest tests/test_engine_bump_companions.py tests/test_engine_bump_index_validation.py -q`

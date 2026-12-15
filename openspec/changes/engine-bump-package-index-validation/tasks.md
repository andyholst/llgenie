## Tasks

- [x] Point the work item at its GitHub issue (#7155) as the goal of record
- [x] Extract the tag-candidate loop into `_tag_candidates` in `scripts/engine_bump.py` and keep `_resolve_tag`'s signature and behavior unchanged (`tests/test_engine_pins_hold.py` keeps passing)
- [x] Add `_pip_package(skill)` (reads the skill's `=={version}` pip install step) and `index_versions(pkg)` (PyPI JSON, injectable fetcher, loud fail-open on read error) to `scripts/engine_bump.py`
- [x] Make `plan()` rank the newest INSTALLABLE tag newer than the pin, print one refusal verdict per refused tag, and emit a `status: unsatisfiable pin` row when nothing installable is newer
- [x] Make `bump()` stop with the unsatisfiable verdict and `bump_daily()` print + skip it (no PR, no files, no bump)
- [x] Cover the seam with `tests/test_engine_bump_index_validation.py` (refusal with no writes, installable-ranking, non-pip untouched, manual verdict, fail-open) driven by a fake index, no network
- [x] Record the lane in `agent-wiki/` and `docs/changes.d/`, then regenerate the derived corpus
- [x] Verify every gate locally at the head before pushing: `make -s lint check-conflict-markers check-wiring` and `~/llama-gguf-tools/.venv/bin/python3 -m pytest tests/test_engine_bump_index_validation.py tests/test_engine_pins_hold.py -q`

# Proposal: make agent-wiki/index.md a dynamic reference, not a per-PR rendered artifact

## Why

Every PR that adds an `agent-wiki/` record has to carry the regenerated `agent-wiki/index.md` — a
~218 KB whole-corpus render that `check-wiki-index` byte-compares against the tree (issue #6194).
The file changes with every record addition, so it conflicts on every rebase onto `main` and is the
single most conflict-prone derived surface in the lane workflow. Measured across the 2026-12-13
sweep: `agent-wiki/index.md` conflicted and had to be re-resolved and re-rendered on the #6901,
#6387 and #6493 lanes. `scripts/lane_derived.py` (#6589) added a canonical rebase resolution, but
the per-PR carry and the byte-compare sensitivity remain — the owner asked for a smarter way: the
index does not have to be created for a PR at all, and a dynamic reference file should point at it.

## What Changes

- `agent-wiki/index.md` becomes a small, stable dynamic-reference stub: it names the generator
  (`make wiki-index-build`), the on-demand render path (`agent-wiki/.build/index.md`, gitignored)
  and the gate. It carries no page list and no census, so nothing in it changes per PR.
- `make wiki-index-build` renders the full index to `agent-wiki/.build/index.md` and no longer
  appends to `agent-wiki/log.md` — `wiki-log-append` stays the only sanctioned log path, so the log
  stops churning per render. The committed `agent-wiki/log.md` already carries 92 dated entries, so
  the log-empty check keeps passing.
- `make check-wiki-index` checks buildability instead of committed bytes: the stub is intact
  (byte-compare against the script's `STUB` constant), the full index renders cleanly from the
  corpus, names every page on disk, and links nothing that is gone. It never compares a committed
  render, so adding a note never dirties the tree.
- `scripts/lane_derived.py` drops `agent-wiki/index.md` and `agent-wiki/log.md` from
  `DERIVED_FILES` — they no longer churn per lane — and its render order keeps running
  `wiki-index-build` (now a no-op on tracked files).
- `.gitignore` gains `agent-wiki/.build/`.

## Scope

- `scripts/wiki_index.py`: `STUB` constant; `build` writes the build path; `find_violations`
  rewritten to stub-intact + buildability checks (no committed-render byte compare); `report`
  wording.
- `agent-wiki/index.md`: replaced by the stub.
- `mk/gates.mk`: `wiki-index-build` and `check-wiki-index` help text.
- `scripts/lane_derived.py`: `DERIVED_FILES` shrinks by the two surfaces.
- `tests/test_wiki_index.py`: rewritten for the new semantics.

## Out of scope (filed as side issues)

- `data/wiki-graph.json` and `agent-wiki/entities/` keep their committed-render semantics
  (#6186, #6215); the same build-not-commit treatment for those surfaces is #6904.
- The readability byte cap stays #6376's own work.

## Risk

The stub is excluded from schema validation (`wiki_schema.NON_PAGE_NAMES`) and skipped by every
corpus consumer (`wiki_line`, `wiki_lookup`), so nothing reads its content as corpus. The compiled
index stays one command away, and `wiki-index-report` keeps printing the census.

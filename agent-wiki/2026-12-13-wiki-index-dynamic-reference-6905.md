# 2026-12-13 — the wiki index stops being a per-PR rendered artifact: a dynamic reference (#6905)

## What was verified

- Cause: `agent-wiki/index.md` is a ~218 KB whole-corpus render that `check-wiki-index`
  byte-compares against the tree (issue #6194), so every PR adding a wiki record has to carry the
  regenerated index, it conflicts on every rebase onto `main`, and it is the single most
  conflict-prone derived surface in the lane workflow. Measured across the 2026-12-13 sweep: the
  index conflicted and had to be re-resolved and re-rendered on the #6901, #6387 and #6493 lanes.
- Fix: `agent-wiki/index.md` is now a small, stable dynamic-reference stub (a pointer to the
  generator, the on-demand render path and the gate). `make wiki-index-build` renders the full index
  to `agent-wiki/.build/index.md` (gitignored) and no longer appends to the log — `wiki-log-append`
  stays the only sanctioned log path, so the log stops churning per render. `make check-wiki-index`
  checks the stub is intact and the render builds cleanly from the corpus (every page named, nothing
  gone linked); it never compares a committed render, so adding a note never dirties the tree.
- `scripts/lane_derived.py` (#6589) drops `agent-wiki/index.md` and `agent-wiki/log.md` from
  `DERIVED_FILES`: neither surface churns per lane any more, and a stale branch's index conflict is
  now a named real conflict resolved by hand, never auto-taken on the base side.
- Every consumer was verified safe first: `wiki_line`, `wiki_lookup`, `web_evidence` and
  `wiki_schema` all skip `index.md` during traversal, so no reader consumes the committed render —
  the index was a pure rendered surface guarded only by byte-comparison gates.
- Proven by the rewritten suite (13 tests: stub-intact, build-not-commit, add/delete leaves the tree
  clean, build byte-identical, log append-only) and the real-corpus gates
  (`make check-wiki-index`, `make check-docs`, `make check-wiki-schema`, `make lint` all rc=0).
  Spec: `openspec/changes/wiki-index-dynamic-reference`.

Related: [the wiki entity pages and graph gate lane](2026-12-06-wiki-entity-pages-6215.md).

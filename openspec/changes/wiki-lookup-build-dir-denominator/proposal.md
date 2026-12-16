# Proposal: the lookup gate ignores dot-directory artifacts

## Why
`make wiki-index-build` writes its generated index to `agent-wiki/.build/index.md`; the lookup
gate's note denominator (`scripts/wiki_lookup.py::notes()`) counts every `.md` under the wiki, so on
any host that has rendered the index — every lane host — `make check-wiki-lookup` reddens with a
count mismatch against the committed graph (which never enumerates dot-dirs). Measured 2026-12-16:
graph 1329, tree 1330. Issue #7175.

## What Changes
- `notes()` skips any relative path component starting with `.` (covers `.build`, and any future
  dot-dir artifact, the same way `wiki_graph`'s page families already do).
- A unit test plants a `.build/index.md` in the fixture corpus and asserts the gate stays green.

## Impact
No other consumer of `notes()` sees a behavior change beyond the artifact exclusion.

# 2026-12-16 — the lookup gate stops counting dot-dir build artifacts

Landed on issue #7175 in PR #7178.

**Verified:** `make wiki-index-build` writes `agent-wiki/.build/index.md`; `notes()` counted it and
`make check-wiki-lookup` reddened on every lane host (measured 1329 graph vs 1330 tree). The
denominator now skips any relative component starting with `.`. Live repro: after rendering the
index into the worktree, the gate reports OK (1327 notes) with the artifact still on disk. 10
fixture tests pass.

See also [[2026-12-09-ci-gate-tiers-6575]] (the battery that trips over it first).

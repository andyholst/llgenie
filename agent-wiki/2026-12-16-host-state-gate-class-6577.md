# 2026-12-16 — a HOST-STATE tier so machine drift cannot red the main battery

Landed on issue #6577 in PR #7190.

**Verified:** `make main-freshness` stopped at `check-engine-launchers` because it compares
`~/bin/llgenie-engine-*` against the committed plan — machine state no lane can change. The
tier now carries `HOST_STATE`; the battery still runs the gate but prints
`[host-state] WARN ...` and exits 0, `STRICT=1` restores red. The PR-lane sequence never
includes it. 14 tier tests pass; `make check-gate-tiers` green.

**Decision:** keep running host-state gates inside `main-freshness` (not drop them) — a stale
launcher silently runs an older pinned engine (#842), so the drift must stay visible every
battery, just not lane-blocking.

See also [[2026-12-09-ci-gate-tiers-6575]] (the PR-local/ambient split this extends).

# Tasks: engine-bump-restamp-after-push

- [x] 1. Issue #7288 filed with the measured defect (force-push orphans the cited AGENTS sha; run 49837129901 reddened five lanes).
- [x] 2. OpenSpec change written and `make openspec-validate NAME=engine-bump-restamp-after-push` passes.
- [x] 3. `restamp_after_push` implemented in scripts/engine_bump_rebase.py: measure merge-base(origin/main, new head), stamp through bot_preflight.stamp_body, write only through scripts/pr_body_write.py, tally restamped/unrestamped, never roll back.
- [x] 4. Regression tests in tests/test_engine_bump_rebase.py: loop restamps only after a successful rebase; refused seam stays rebased with rc=0; authority refusal tallied without firing the seam; happy path rewrites the pair flush-left and drops the orphan sha; unreadable body fails closed — `pytest tests/test_engine_bump_rebase.py -q` green.
- [x] 5. agent-wiki note + docs/changes.d row + `make changes-index` + `make wiki-graph` render.
- [x] 6. `make -s lint` and `make -s check-docs` green on the shipped tree.

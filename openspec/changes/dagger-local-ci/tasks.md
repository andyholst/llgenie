# Tasks: dagger-local-ci

- [x] Write `scripts/dagger_inventory.py` (parse .yml.bak → dagger/contracts.json, scope out publish pipelines)
- [x] Write `dagger/module/src/index.ts` (load contract, execute read-only steps inside a Dagger container via the dagger binary, write dagger/out/<pipeline>.log)
- [x] Add `make dagger-inventory`, `make dagger-inventory-check`, `make dagger-check`, `make dagger-run` (mk/dagger.mk, invoking the `dagger` binary)
- [x] Write `tests/test_dagger_inventory.py` — RED on the base tree
- [x] Regenerate `dagger/contracts.json` and run `make dagger-check`
- [x] Update `.gitignore` (add `dagger/out/`)
- [x] Update `AGENTS.md` — never publish GHCR images, never run GitHub workflows ever again; CI runs locally via Dagger/make with a generated output log for PR comments
- [x] Run `tests/test_dagger_inventory.py`, `make dagger-check` and `make openspec-validate NAME=dagger-local-ci`
- [x] Update issue #4 body + PR #5 body (dagger binary wiring, honest container limits) — done 2026-12-18
- [x] Add `scripts/bootstrap_dagger.py` — install/reuse the pinned Dagger CLI (read-back, sha256 fail-closed, cache path + print path)
- [x] Extend `dagger/module/src/index.ts` with the declarative `run-chain` (per-stage images, install + commands, verdict lines, chain_rc)
- [x] Add `dagger/chains.json` (inventory-check + unit-tests, python:3.11-bookworm images, no host venv) and `make dagger-ci` / `make dagger-bootstrap` (mk/dagger.mk, Makefile .PHONY)
- [x] Add `check_daemon()` + `--doctor` to `scripts/bootstrap_dagger.py`; add `make dagger-doctor`; gate `dagger-run`/`dagger-ci` on `--doctor`; add `tests/test_bootstrap_dagger.py` — verified: 17 tests pass, `make dagger-doctor` rc=0 (docker server 29.10.1), PATH-without-docker rc=2 names the daemon, PATH-less install downloads the pinned v0.21.12 with sha256 fail-closed — 2026-12-19
- [x] Pin the chain's repo context: `dagger/chains.json` declares `repo.url` + git-identity `prep`; `make dagger-ci` passes `--repo-ref=$(git rev-parse HEAD)`; each stage container clones the repo and checks out that commit (fixes #7) — pinned by tests/test_bootstrap_dagger.py::test_the_chain_declares_a_pinned_repo_context
- [x] Run `make dagger-ci` on the pushed commit; record the per-stage verdicts, confirm `git ls-files`-dependent tests (tests/test_lint_linefeeds.py) pass in-container (issue 7 closed), and confirm the remaining reds are named. Verified on commit 805391230fc9ec396d2d3f6093fb431885bbe485: clone pinned (`# repo: https://github.com/andyholst/llgenie @ 805391230…`), `verdict=inventory-check 0`, `verdict=unit-tests 1` — 374 failed / 5494 passed / 13557 deselected in 24:32; 373 are the issue 6 family (identical to the host battery), 1 is the named test_worktree_prune worktree-registration artifact (filed as its own issue), 0 are git-ls-files artifacts — `tests/test_lint_linefeeds.py` passes in-container.

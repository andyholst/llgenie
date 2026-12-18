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

# mk/dagger.mk — local Dagger CI targets (issue #4).
#
# Every llgenie pipeline lives as a .yml.bak file (GitHub Actions is disabled). This
# Makefile block inventories and executes those pipelines locally on the host THROUGH the
# dagger binary:
#   make dagger-inventory          regenerate dagger/contracts.json from the .yml.bak files
#   make dagger-inventory-check    fail (exit 1) if the committed contract is stale
#   make dagger-check               fail (exit 2) on a missing make target or a scoped-out pipeline
#   make dagger-run RUN=<pipeline>  run a pipeline through the dagger binary against the repo;
#                                  write dagger/out/<pipeline>.log (the log an agent posts as
#                                  a PR comment) and exit non-zero on any failing job
#   make dagger-list                list pipelines and their scopes
#
# No image is built, no GHCR image is published, no GitHub workflow is started, and
# no write (merge/comment/publish) runs without DAGGER_ALLOW_WRITE=1.
DAGGER_PY   ?= $(if $(wildcard $(HOME)/llama-gguf-tools/.venv/bin/python),$(HOME)/llama-gguf-tools/.venv/bin/python,python3)
DAGGER_BIN  ?= $(shell command -v dagger 2>/dev/null)
DAGGER_OUT  ?= $(CURDIR)/dagger/out
DAGGER      ?= $(DAGGER_PY) scripts/dagger_inventory.py

dagger-inventory: ## Regenerate dagger/contracts.json from the .yml.bak files (read-only)
	$(DAGGER) --out dagger/contracts.json

dagger-inventory-check: ## Fail (exit 1) if the committed contract is stale vs the live .yml.bak files
	$(DAGGER) --check

dagger-check: ## Fail (exit 2) if any job names a make target missing from the Makefile, or a scoped-out pipeline is invoked
	$(DAGGER) --check-targets

dagger-run: ## Execute a pipeline's read-only steps through the dagger binary; log at dagger/out/<pipeline>.log (RUN=<pipeline>)
	@if [ -z "$(DAGGER_BIN)" ]; then echo 'dagger-run: dagger binary not found on PATH (see dagger/module/)' >&2; exit 2; fi
	@mkdir -p dagger/out
	@$(DAGGER_BIN) call -m dagger/module run-pipeline \
		--pipeline-id=$(RUN) \
		--allow-write=$(if $(ALLOW),true,false) \
		--directory-arg=. \
		--progress plain > dagger/out/$(RUN).log
	@cat dagger/out/$(RUN).log
	@if grep -E '^(verdict=.* (1|2|3|4|5|6|7|8|9|[0-9]{2,})|REFUSED:|unknown pipeline)' dagger/out/$(RUN).log > /dev/null; then \
		echo "dagger-run: pipeline $(RUN) FAILED (see dagger/out/$(RUN).log)" >&2; exit 1; \
	fi

dagger-list: ## List every pipeline, its scope, write class and job count
	$(DAGGER_PY) scripts/dagger_run.py --list

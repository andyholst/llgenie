# mk/dagger.mk — local Dagger-seam CI targets (issue #4).
#
# Every llgenie pipeline lives as a .yml.bak file (GitHub Actions is disabled). This
# Makefile block inventories and executes those pipelines locally on the host:
#   make dagger-inventory          regenerate dagger/contracts.json from the .yml.bak files
#   make dagger-inventory-check    fail (exit 1) if the committed contract is stale
#   make dagger-check               fail (exit 2) on a missing make target or a scoped-out pipeline
#   make dagger-run RUN=<pipeline>  execute a local pipeline's steps locally via make;
#                                  write dagger/out/<pipeline>.log and print per-job verdicts
#   make dagger-list                list pipelines and their scopes
#
# No image is built, no GHCR image is published, no GitHub workflow is started, and
# no write (merge/comment/publish) runs without DAGGER_ALLOW_WRITE=1.
DAGGER_PY   ?= $(if $(wildcard $(HOME)/llama-gguf-tools/.venv/bin/python),$(HOME)/llama-gguf-tools/.venv/bin/python,python3)
DAGGER_OUT  ?= $(CURDIR)/dagger/out
DAGGER      ?= $(DAGGER_PY) scripts/dagger_inventory.py

dagger-inventory: ## Regenerate dagger/contracts.json from the .yml.bak files (read-only)
	$(DAGGER) --out dagger/contracts.json

dagger-inventory-check: ## Fail (exit 1) if the committed contract is stale vs the live .yml.bak files
	$(DAGGER) --check

dagger-check: ## Fail (exit 2) if any job names a make target missing from the Makefile, or a scoped-out pipeline is invoked
	$(DAGGER) --check-targets

dagger-run: ## Execute a pipeline's read-only steps locally via make; log file at dagger/out/<pipeline>.log (RUN=<pipeline>)
	$(DAGGER_PY) scripts/dagger_run.py --pipeline $(RUN) $(if $(ALLOW),--allow-write,)

dagger-list: ## List every pipeline, its scope, write class and job count
	$(DAGGER_PY) scripts/dagger_run.py --list

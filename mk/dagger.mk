# mk/dagger.mk — local Dagger CI targets (issue #4).
#
# Every llgenie pipeline lives as a .yml.bak file (GitHub Actions is disabled). This
# Makefile block inventories and executes those pipelines locally on the host THROUGH the
# pinned Dagger CLI:
#   make dagger-bootstrap          install or reuse the pinned Dagger CLI (#4; prints the resolved path)
#   make dagger-doctor             bootstrap + prove a container daemon is reachable (exit 2 if not)
#   make dagger-inventory          regenerate dagger/contracts.json from the .yml.bak files
#   make dagger-inventory-check    fail (exit 1) if the committed contract is stale
#   make dagger-check               fail (exit 2) on a missing make target or a scoped-out pipeline
#   make dagger-run RUN=<pipeline>  run a pipeline through the dagger binary against the repo;
#                                  write dagger/out/<pipeline>.log (the log an agent posts as
#                                  a PR comment) and exit non-zero on any failing job
#   make dagger-ci                 run the declarative chain in dagger/chains.json through the
#                                  dagger binary — one make command, per-stage images, in order,
#                                  on the pinned commit (`git rev-parse HEAD`): the module builds
#                                  each stage's repo context from a git clone of that commit, so
#                                  the stages see a working .git inside the container (#7). The
#                                  python unit tests run inside the chain, no host venv.
#   make dagger-list                list pipelines and their scopes
#
# The pinned Dagger CLI is resolved by scripts/bootstrap_dagger.py (reads the pin from
# dagger/module/dagger.json, verifies it, and installs it under ~/.cache/tools/dagger/<tag>/bin/
# when absent or mismatched). Every dagger target resolves the binary lazily via that script,
# so an unpinned or missing dagger on the system PATH never silently wins.
#
# No image is built, no GHCR image is published, no GitHub workflow is started, and
# no write (merge/comment/publish) runs without an explicit flag.
DAGGER_PY   ?= $(if $(wildcard $(HOME)/llama-gguf-tools/.venv/bin/python),$(HOME)/llama-gguf-tools/.venv/bin/python,python3)
DAGGER_OUT  ?= $(CURDIR)/dagger/out
DAGGER      ?= $(DAGGER_PY) scripts/dagger_inventory.py

dagger-bootstrap: ## Install or reuse the pinned Dagger CLI (#4); prints the resolved path
	@python3 scripts/bootstrap_dagger.py

dagger-doctor: ## Bootstrap the pinned CLI and prove a container daemon is reachable (exit 2 when the daemon is missing)
	@python3 scripts/bootstrap_dagger.py --doctor > /dev/null

dagger-inventory: ## Regenerate dagger/contracts.json from the .yml.bak files (read-only)
	$(DAGGER) --out dagger/contracts.json

dagger-inventory-check: ## Fail (exit 1) if the committed contract is stale vs the live .yml.bak files
	$(DAGGER) --check

dagger-check: ## Fail (exit 2) if any job names a make target missing from the Makefile, or a scoped-out pipeline is invoked
	$(DAGGER) --check-targets

dagger-run: ## Execute a pipeline's read-only steps through the dagger binary; log at dagger/out/<pipeline>.log (RUN=<pipeline>)
	@if [ -z "$(RUN)" ]; then echo 'dagger-run: RUN=<pipeline> required' >&2; exit 2; fi
	@BIN="$$(python3 scripts/bootstrap_dagger.py --doctor)" || exit 2; \
	mkdir -p $(DAGGER_OUT) && \
	"$$BIN" call -m dagger/module run-pipeline \
		--pipeline-id=$(strip $(RUN)) \
		--allow-write=$(if $(ALLOW),true,false) \
		--directory-arg=. \
		--progress plain > "$(DAGGER_OUT)/$(strip $(RUN)).log" </dev/null
	@cat "$(DAGGER_OUT)/$(strip $(RUN)).log"
	@if grep -E '^(verdict=.* (1|2|3|4|5|6|7|8|9|[0-9]{2,})|REFUSED:|unknown pipeline)' "$(DAGGER_OUT)/$(strip $(RUN)).log" > /dev/null; then \
		echo "dagger-run: pipeline $(strip $(RUN)) FAILED (see $(DAGGER_OUT)/$(strip $(RUN)).log)" >&2; exit 1; \
	fi

dagger-ci: ## Run the declarative chain (dagger/chains.json) through the pinned dagger binary on the pinned commit — the python unit tests run inside the chain's python image (log at dagger/out/ci.log)
	@BIN="$$(python3 scripts/bootstrap_dagger.py --doctor)" || exit 2; \
	mkdir -p $(DAGGER_OUT) && \
	"$$BIN" call -m dagger/module run-chain \
		--chain-arg=dagger/chains.json \
		--directory-arg=. \
		--repo-ref=$$(git rev-parse HEAD) \
		--progress plain > "$(DAGGER_OUT)/ci.log" </dev/null
	@cat "$(DAGGER_OUT)/ci.log"
	@if grep -E '^verdict=.* (1|2|3|4|5|6|7|8|9|[0-9]{2,})|^chain_rc=[1-9]' "$(DAGGER_OUT)/ci.log" > /dev/null; then \
		echo "dagger-ci: chain FAILED (see $(DAGGER_OUT)/ci.log)" >&2; exit 1; \
	fi

dagger-list: ## List every pipeline, its scope, write class and job count
	$(DAGGER_PY) scripts/dagger_run.py --list

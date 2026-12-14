# Tasks

- [x] `agents/rules/loop-gate.md` carries the Loop gate section verbatim from main (573 lines,
  38,082 bytes: eleven `###` sub-rules plus the test-tiers subsection) and `AGENTS.md` keeps a
  pointer with `make loop` and the link
- [x] the rebase restoration: main's `121615c75` (#6578) added `### The test tiers: ...` inside the
  Loop gate section; the lane's move carried it into `agents/rules/loop-gate.md` and the rebase
  replay left `AGENTS.md` without it, reddening `make check-test-tiers`
  (`contract-not-in-agents-md`). Restored as a standalone `## The test tiers: ...` section in
  `AGENTS.md` (main's contract verbatim, promoted to `##`) and the rule file rebuilt from main's
  current section body; `make -s check-test-tiers` rc=0, `make -s check-agents-audit` rc=0
  (32 sections), `~/llama-gguf-tools/.venv/bin/python3 -m pytest
  tests/test_agent_rules_split.py -q` rc=0 (3 passed)
- [x] `scripts/agents_audit.py` implements `report` (prints the census, exits 0) and `check` (fails RED
  on a root section over `ROOT_SECTION_MAX_LINES = 160`, a dangling rule link, an orphan rule file, or
  a rule file with no `# ` heading)
- [x] `make agents-audit` and `make check-agents-audit` are declared in `mk/gates.mk` with `##` help
  lines and `.PHONY`, and both are wired into `scripts/ci_unit.py`'s `MAKE_SEQUENCE`
- [x] `scripts/issue_bot_gates.py` classifies both targets, `scripts/package-layers.json` places
  `agents_audit` in `Structural gates`, and `docs/BOTS.md` documents the split in prose
- [x] `tests/test_agent_rules_split.py` asserts the section left the root file, the rule file exists,
  and all eleven sub-rule headings are present; `tests/test_no_skip_guard.py` now reads the root file
  plus `agents/rules/*.md` as one corpus
- [x] `tests/test_ci_unit_stage.py` is re-anchored to the 91-command sequence with the two insertions
  named against issue #6204
- [x] `openspec/changes/loop-gate-split/` (proposal, spec delta, tasks) validates:
  `NAME=loop-gate-split make openspec-validate` rc=0, and `make -s check-agents-audit` rc=0 reports
  "32 sections, none over 160 lines, and every rule link resolves"
- [x] `make -s lint check-docs check-wiring check-workflows check-wiki-schema check-wiki-index
  check-wiki-graph check-wiki-entities check-agents-budget check-package-layers check-fleet-docs-freshness
  check-fleet-sop check-issue-bodies check-agent-skills check-report-hygiene` all rc=0 on this tree
- [x] `~/llama-gguf-tools/.venv/bin/python3 -m pytest tests/test_agent_rules_split.py
  tests/test_no_skip_guard.py tests/test_ci_unit_stage.py tests/test_package_layers.py
  tests/test_agent_profiles.py -q` rc=0

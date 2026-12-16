# 2026-12-16 — fold the planner's live profile rulebook into the tree

Landed on issue #7176 in PR #PENDING.

**Verified:** twelve live `llgenie-planner` files newer than the tree: the grounded-citations
skill expansion (`SKILL.md`, `sources.py`, `citation_ledger.py`, `citation_provenance.py`,
`citation_reports.py`, `references/report-provenance.md`), the arxiv SKILL + `search_arxiv.py`
metadata work, and the connector-wording edits in the email/media/meeting/weekly skills. All
folded live-first. Four findings (ci-pipelines SOUL, tester SOUL, llm-wiki SKILL, pr-reviever
reference) were tree-newer fleet-docs rewrites — cleared by the sync, no repo change.
The youtube docs-URL line was checked against both domains before adoption.

See also [[2026-10-31-docs-planner-ref-live-sync-1206]] (the same live-first fold-in pattern) and [[entities/llgenie-planner]].

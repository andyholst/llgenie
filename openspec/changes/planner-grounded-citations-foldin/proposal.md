# Proposal: fold the planner's live profile edits into the tree

## Why
`make check-agent-profiles` is red: the live `llgenie-planner` profile carries twelve files newer than
their tree copies — the grounded-citations expansion (ledger, provenance, reports, provenance
reference) plus connector-wording and arxiv-metadata edits. The sync direction is tree-to-live, so
those instructions exist only in one profile's live state and would be lost on a profile reset; they
also keep a repo gate red on every host. Issue #7176.

## What Changes
- Fold live content in for the twelve planner files whose live side is newer (grounded-citations
  skill + three scripts + reference, `research/arxiv` SKILL + `search_arxiv.py`, and the
  email/media/productivity skill edits dated 2026-12-08 to 2026-12-15).
- The four findings whose tree side is newer (ci-pipelines SOUL, tester SOUL, documentation-maintainer
  llm-wiki SKILL, pr-reviever reference) get no repo change: `make sync-agent-profile` rewrites live
  from the tree and clears them as a host action after landing.

## Impact
No gate, target, or test change — pure instruction corpus. The gate's ratchet and budget pass unchanged.

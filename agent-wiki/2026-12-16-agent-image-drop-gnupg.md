# 2026-12-16 agent image drops the gnupg suite for gpgv (issues #7137, #7138, #7139)

Issue: the agent image's runtime apt layer installed `gnupg`, and the agent-image scan flagged
`gpg`, `gpg-agent` and `gnupg-l10n` for CVE-2026-24882 — a stack-based buffer overflow in GnuPG's
tpm2daemon, fixed upstream only in 2.5.17, which Debian's bookworm/trixie suites will not reach.
The suite had one job: verifying the GitHub CLI apt repo, whose keyring is referenced via
`signed-by=`.

## What changed

- `containers/agent/Dockerfile`: the runtime package line swaps `gnupg` for `gpgv` — the signature
  verifier apt's `signed-by=` keyring path uses, built from the GnuPG source but without the agent,
  tpm2daemon, or l10n packages. The keyring write and `signed-by=` reference are byte-identical.
- `tests/test_agent_image_refresh.py::test_agent_apt_layer_carries_no_gnupg_suite`: asserts `gpgv`
  is installed, the five suite packages are not, and the keyring survives — re-adding `gnupg`
  reddens the battery.
- OpenSpec change `agent-image-drop-gnupg` (validates).

## Verification

- `pytest tests/test_agent_image_refresh.py -q` rc=0 (14 passed), `make openspec-validate` rc=0,
  `make lint` rc=0, full `make test-unit` rc=0 recorded on the PR.
- The post-merge arm (rebuild + re-scan via `publish-agent-image.yml`) is the remaining step of
  issues #7137/#7138/#7139; it must show no `gpg`/`gpg-agent`/`gnupg-l10n` findings.

PR: #7193

## Related records

- [2026-10-27 security issues bot](2026-10-27-security-issues.md) — the pipeline that filed
  #7137/#7138/#7139 from the agent-image scan; this record closes its finding by removal.

# agent-image-drop-gnupg — proposal

Issues: [#7137](https://github.com/asimov-agent/llgenie/issues/7137), [#7138](https://github.com/asimov-agent/llgenie/issues/7138), [#7139](https://github.com/asimov-agent/llgenie/issues/7139)

## Why

The agent image's apt line installs `gnupg`, which drags in `gpg`, `gpg-agent` and `gnupg-l10n`.
Trivy's agent-image scan flagged all three for **CVE-2026-24882** — a stack-based buffer overflow in
GnuPG's tpm2daemon (fixed only upstream in 2.5.17; Debian's bookworm/trixie suites carry 2.2/2.4, so
no in-distro fix will arrive). The suite has exactly one job in the image: verify the GitHub CLI apt
repo, whose keyring is referenced with `signed-by=`. Modern apt verifies that binary keyring with
`gpgv`, the signature-checker built from the GnuPG source that contains **no agent and no tpm2daemon**.
So the vulnerable family can be removed outright instead of patched forever.

## What Changes

- **`containers/agent/Dockerfile`**: the runtime-package install line swaps `gnupg` for `gpgv` and
  keeps the GitHub CLI keyring setup byte-identical (`signed-by=` path unchanged).
- The image gains no apt key-management surface: `gpg`, `gpg-agent`, `gnupg-l10n` and `gpgsm` are not
  installed, and their CVE entries disappear with the packages.

## Impact

- Affected capability: `agent-image-drop-gnupg` (new).
- Affected file: `containers/agent/Dockerfile` (one package-list token).
- Downstream: `publish-agent-image.yml` rebuilds and re-scans the image after merge; #7137/#7138/#7139
  state their remaining AC arm as that post-merge re-scan showing no `gpg`/`gpg-agent`/`gnupg-l10n`
  findings.

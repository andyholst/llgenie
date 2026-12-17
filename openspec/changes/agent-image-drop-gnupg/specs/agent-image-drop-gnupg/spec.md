# agent-image-drop-gnupg — delta spec

## ADDED Requirements

### Requirement: The agent image carries no GnuPG suite

The agent image's runtime apt package list SHALL install `gpgv` and SHALL NOT install the `gnupg`
suite — no `gpg`, no `gpg-agent`, no `gnupg-l10n`, no `gpgsm` — because CVE-2026-24882 affects the
suite's tpm2daemon and Debian's suites will not reach the 2.5.17 fix. The GitHub CLI repository
`signed-by` keyring setup SHALL remain unchanged, verified by apt's built-in `gpgv`.

#### Scenario: The runtime package list swaps the suite for the verifier

- **WHEN** the agent image Dockerfile's runtime apt install line is read
- **THEN** it lists `gpgv` AND it does not list `gnupg`

#### Scenario: The keyring reference survives the swap

- **WHEN** the agent image Dockerfile is read after the swap
- **THEN** it still writes the GitHub CLI keyring to `/usr/share/keyrings/githubcli-archive-keyring.gpg`
  and references it via `signed-by=`

#### Scenario: A regression re-adds the suite and reddens the battery

- **WHEN** a change re-adds `gnupg` to the runtime apt package list
- **THEN** the agent-image refresh unit test exits non-zero

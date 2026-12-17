# disable-fork-pipeline-execution — tasks

- [ ] Rename all forty `.github/workflows/*.yml` to `*.yml.bak` via `git mv` (byte-identical)
- [ ] Run `make check-workflows` and `make check-ci-discipline` on the renamed tree; re-point any test that hard-expects a named `.yml` workflow and record the measured rc
- [ ] `make openspec-validate NAME=disable-fork-pipeline-execution` exits 0
- [ ] `make lane-preflight` reports OK on the committed tree
- [ ] Agent-wiki record named in commit cites issue #1 and the PR number
- [ ] Before push: rebase onto `origin/main` and record `git rev-parse --short HEAD` for the PR proof stamp

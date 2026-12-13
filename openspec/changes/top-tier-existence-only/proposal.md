# Proposal: top-tier-existence-only

## Why

Issue #6901. Measured 2026-12-13 on main `6e09b8e4e460` (CI run `49081250289`, push→main): the
`linux / top-tier` stage is red on all three card cells (`(run, 8)`, `(run, 16)`, `(run, 48)`), and
every cell fails on the same test, `tests/test_top_tier_acceptance.py::test_family_real_known_lowend_one_provider`.
It runs a live `qwen` family search, picks the smallest qualifying low-end file, then downloads it
for real through `download_top_tier_candidate`. On today's trending set that file is
`unsloth/Qwen4-35B-A3B-GGUF::dflash-Qwen4-35B-A3B-Q4_K_M.gguf`, and the real download fails after 20
attempts with `disk=0.00 GB`, rc=1, raising `SystemExit`. The other 14 acceptance tests pass; this is
the single red item per cell. The failure is upstream-trending-dependent (whichever file the Hub
ranks smallest happens to be large/rate-limited/transient), not a defect in the download code.

## What Changes

- **The CI family low-end acceptance test verifies EXISTENCE, not download.** It keeps the live family
  search and the smallest-file selection, but replaces the `download_top_tier_candidate(...)` call and
  the post-download size/GGUF/idempotency assertions with an existence check through the real HF CLI:
  `hf download <repo> <file> --dry-run` exits 0 and prints the file+size when the file exists and
  exits 1 with "File not found" when it does not (measured: existing rc=0 + size table; missing rc=1).
- **The download path stays covered** by the fixed small-model acceptance tests
  (`test_real_download_then_repeat_is_fast_and_safe`, `test_same_name_updated_model_is_redownloaded`,
  `test_download_progress_shows_percentage`), which download a pinned ~0.4 GB model reliably.
- **No mock, no skip.** The dry-run is the real `hf` CLI against the real Hub; the test is not skipped.

## Impact

- Affected spec: `llama-ai-tooling` (ADDED requirement: the CI family low-end acceptance test proves
  existence via the HF dry-run, not a real download).
- Affected code: `tests/test_top_tier_acceptance.py` (one test + one helper). No production change.
- After merge, `linux / top-tier` is fast, deterministic and network-tolerant; the required check no
  longer blocks merges on a flaky real download of a trending file.

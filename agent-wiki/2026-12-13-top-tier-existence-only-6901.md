# 2026-12-13 — the top-tier family low-end test now proves existence, not download (#6901)

## What was verified

- Cause: `test_family_real_known_lowend_one_provider` pulled a real multi-GB model
  (`unsloth/Qwen4-35B-A3B-GGUF`), which fails in the `linux / top-tier` CI cells (run `49081250289`,
  main `6e09b8e4e`: `disk=0.00 GB`, rc=1, `SystemExit`) — the test needs to prove the file EXISTS,
  not that CI can download it.
- Fix: the test now selects the smallest low-end single-file GGUF from the live family search and
  asserts existence with `hf download <repo> <file> --dry-run` (rc=0 present, rc=1 "File not found")
  — no model bytes are transferred. The family search, tier-folder and provider-aware destination
  placement assertions are kept.
- Root cause of the red run: the selection reduced candidates to `os.path.basename`, stripping the
  `MTP/` subfolder, so the MTP-companion exclusion (`"mtp-" in basename`) never matched
  `MTP/dflash-…` and the companion was selected; the probe then asked for a non-existent root-level
  path. The exclusion and the probe now carry the repo-qualified full path.
- The download path stays covered: `test_real_download_then_repeat_is_fast_and_safe` and
  `test_same_name_updated_model_is_redownloaded` still pull real bytes.
- Proven: the rewritten test is green on the branch via the existence-only dry-run,
  `1 passed in ~65s`, no model bytes transferred.
- Spec: `openspec/changes/top-tier-existence-only`.

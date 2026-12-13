# Tasks: top-tier-existence-only

- [x] 1. Add an `_hf_dry_run` helper to `tests/test_top_tier_acceptance.py` that runs the real
      `hf download <repo> <file> --dry-run` and returns the completed process (rc=0 present,
      rc=1 "File not found"); it transfers no bytes.
- [x] 2. Rewrite `test_family_real_known_lowend_one_provider`: keep the live family search and the
      tier/dest-path placement assertions; exclude MTP companion heads by FULL path (the selection
      used `os.path.basename`, which strips the `MTP/` subfolder, so the old `"mtp-" in basename`
      check never matched `MTP/dflash-…` and the file was selected); replace the real
      `download_top_tier_candidate` call with the `_hf_dry_run` existence check on the full path
      (assert rc=0).
- [x] 3. Confirm the download path stays covered by the fixed small-model acceptance tests
      (`test_real_download_then_repeat_is_fast_and_safe`, `test_same_name_updated_model_is_redownloaded`).
- [x] 4. Pre-push proof: the rewritten test is green on the branch via the existence-only dry-run
      check with no model bytes transferred, and issue #6901's acceptance criteria are mirrored in
      the PR body.

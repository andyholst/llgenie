## ADDED Requirements

### Requirement: The CI family low-end acceptance test proves existence, not download

WHEN the CI top-tier family low-end acceptance test
(`tests/test_top_tier_acceptance.py::test_family_real_known_lowend_one_provider`) runs, THEN it
proves the chosen low-end file EXISTS on the Hub and transfers NO model bytes (issue #6901):
- it runs the live `qwen` family search and selects the smallest qualifying low-end file
  (single-file, non-sharded, non-projector, non-MTP, q2..q8, <= 2 GB) — loud failure, never a skip;
- it computes the provider-aware tier folder + destination path and asserts they are correct;
- it verifies existence with the real HF CLI dry-run `hf download <repo> <file> --dry-run`
  (exit 0 + size table when present; exit 1 "File not found" when absent) and asserts exit 0;
- it does NOT call `download_top_tier_candidate` and asserts no post-download size/GGUF/idempotency —
  the real download path stays covered by the fixed small-model acceptance tests
  (`test_real_download_then_repeat_is_fast_and_safe`, `test_same_name_updated_model_is_redownloaded`).

#### Scenario: The chosen low-end file is proven present without a download

- **WHEN** the family search selects the smallest qualifying low-end file
- **THEN** `hf download <repo> <file> --dry-run` exits 0, the tier/dest placement is asserted, and no
  model bytes are transferred

#### Scenario: A missing file fails the existence check

- **WHEN** the dry-run reports "File not found" (exit 1)
- **THEN** the test fails, proving the existence check is real and not vacuous

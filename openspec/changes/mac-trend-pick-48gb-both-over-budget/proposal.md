# Proposal: 48GB flash-next live test — require BOTH formats over budget

## Why
`ci-hf-live` reddens on trending rotation: `test_flash_next_on_48gb_says_tensorfold_needs_more_memory`
selects rows by TensorFold MLX size alone, but a row with a huge MLX build and a
small GGUF quant is installable via llama.cpp, so its engine list is non-empty and
the "no engine fits" scenario's premise fails. Measured at main `8ad2064b9`
(run 49709040311): `deepseek-v4.1-flash` matched with MLX 222 GB / GGUF 0.9 GB.

## What Changes
- The test's row-selection loop requires BOTH the smallest TensorFold MLX and the
  smallest GGUF weight to exceed the budget, using the same helpers the pick logic
  reads (`gguf_repo`/`gguf_weights`). The no-name-pin design and the assertions
  are unchanged (issue #7173).

## Impact
- `tests/test_mac_trend_pick.py` only; no shipped behaviour change.
- `ci-hf-live` returns to green on rotation without agent intervention.

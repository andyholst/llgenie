# mac-trend-pick-48gb-both-over-budget

## ADDED Requirements

### Requirement: the 48 GB no-fit scenario selects rows where no format fits
The live-trending selection in `test_flash_next_on_48gb_says_tensorfold_needs_more_memory`
SHALL keep only rows whose smallest TensorFold MLX weight AND whose smallest loadable
GGUF weight both exceed the 48 GB Mac working-set budget.

#### Scenario: a GGUF-small quant does not qualify the row
- **WHEN** a trending row's smallest TensorFold MLX exceeds the budget but its
  smallest GGUF quant fits inside it
- **THEN** that row is not selected for the "no engine fits" assertion

#### Scenario: both formats over budget still qualifies the row
- **WHEN** a trending row's smallest TensorFold MLX and smallest GGUF both exceed
  the budget
- **THEN** the row is selected and the test asserts an empty engine list with the
  needs-more-memory reason naming both sizes and the budget

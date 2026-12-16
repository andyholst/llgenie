# Fixed floors for wheel and jaraco.context in freetoken-rocm (#7134, #7133, PR #7191)

## What was verified against the spec

- `skills/engines/freetoken/SKILL.md` rocm install list raises the toolchain step to
  `python3 -m pip install --no-cache-dir setuptools 'wheel>=0.46.2'
  'jaraco.context>=6.1.0'` with the two CVE numbers as the why;
  `make generate-engine-params ENGINE=freetoken` re-rendered `params/freetoken.json` —
  the engine's Dockerfile is GENERATED from the skill, so the fix belongs in the install
  list, not the Dockerfile (a hand-edit there reddens
  `tests/test_engine_skills.py::test_committed_engine_params_match_the_skills`).
- `containers/engines/pin_exceptions.json`: the rocm toolchain entry re-declared with the
  floors and the security reason; `tests/test_engine_pins.py` + `test_engine_skills.py`
  125 passed.
- Floors taken verbatim from the issues' scan payloads (0.45.1→0.46.2; 5.3.0→6.1.0).

## Key decisions

- Constraint in the install list (executed by `engine_runner.py install` inside the image
  layer) rather than editing the generated Dockerfile — same mechanism as the edge0
  pillow floor (#6488).
- The rocm build's separate upstream `tvm_ffi` failure (#7182) and the GHCR push-scope
  denial (#7154) gate the REBUILD arm, not this repo change.

## Current status

- OpenSpec change `freetoken-wheel-jaraco-floors` validates; rebuild+re-scan is the
  engine lane's verification, pending #7154 and #7182. Full battery proof in the PR body.

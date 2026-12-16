# Proposal: fixed floors for wheel and jaraco.context in the freetoken-rocm image (#7134, #7133)

## Why

trivy reports CVE-2026-24049 (high) against `wheel` 0.45.1 and CVE-2026-23949 (high)
against `jaraco.context` 5.3.0 inside the published
`ghcr.io/asimov-agent/llgenie/freetoken:8e670eee-06918a01-rocm` digest
`sha256:394b95fc...`. Both arrive from the `rocm/pytorch` base's Python toolchain; no
`requirements*.txt` in the repo names them, so the engine's build-time install steps are
the owner (the skill install list, executed by `engine_runner.py install`). The
Dockerfile itself is GENERATED from the skill and must never be hand-edited.

## What Changes

- `skills/engines/freetoken/SKILL.md` (rocm install list): the toolchain step becomes
  `python3 -m pip install --no-cache-dir setuptools 'wheel>=0.46.2'
  'jaraco.context>=6.1.0'` — the fixed floors named in the two issues.
- `make generate-engine-params ENGINE=freetoken` re-renders `params/freetoken.json`;
  `containers/engines/pin_exceptions.json` re-declares the line with the security reason.

## Impact

- The findings close on the next engine-lane rebuild + re-scan of the new digest; no
  local engine build is run (lane rule). The freetoken build currently fails upstream
  on `tvm_ffi` (#7182, tracked separately); this change is independent of it.

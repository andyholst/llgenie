# engine-params Specification (delta)

## ADDED Requirements

### Requirement: a container CVE with a named fixed floor gets the floor in the owning skill's install list
When a scan names a package in a published engine image together with a fixed version,
the engine skill's install steps upgrade it to that floor so the next build carries the
fix — the generated Dockerfile is never hand-edited.

#### Scenario: freetoken-rocm carries both floors
- **Given** the freetoken skill installs its rocm toolchain before the engine build
- **When** `make generate-engine-params ENGINE=freetoken` renders the params
- **Then** the rocm install steps include the toolchain line upgrading `wheel` to
  `>=0.46.2` and `jaraco.context` to `>=6.1.0`, and `pin_exceptions.json` declares the
  line as a security floor (issues #7134, #7133)

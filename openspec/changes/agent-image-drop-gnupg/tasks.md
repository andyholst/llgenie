# agent-image-drop-gnupg — tasks

- [x] `containers/agent/Dockerfile` runtime apt line installs `gpgv` and not `gnupg` (verify: `grep -q gpgv containers/agent/Dockerfile && ! grep -q 'gnupg;' containers/agent/Dockerfile`)
- [x] a unit test asserts `gpgv` is installed and the suite is not, plus the `signed-by` keyring survival (verify: `pytest tests/test_agent_image_refresh.py -q` rc=0)
- [x] `make openspec-validate NAME=agent-image-drop-gnupg` rc=0
- [x] `make lint` rc=0
- [x] the full unit battery is green on the final tree (verify: `make test-unit` rc=0)

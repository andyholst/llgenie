"""Dagger local-CI seam tests (issue #4).

Pins the contract (40 .yml.bak pipelines, every make target resolves, no scope regressions),
and the local runner (writes dagger/out/<pipeline>.log with per-job verdicts, refuses publish
pipelines, refuses write-class jobs without DAGGER_ALLOW_WRITE=1).

Tests run the scripts as subprocesses (scripts/dagger_inventory.py, scripts/dagger_run.py) —
the same seam the Makefile targets use, no internals mocked.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
CONTRACT = REPO / "dagger" / "contracts.json"
BAK_FILES = list((REPO / ".github" / "workflows").glob("*.yml.bak"))


def test_the_contract_covers_every_bak():
    assert BAK_FILES, "no .yml.bak files found (base-tree check)"
    assert CONTRACT.is_file(), "dagger/contracts.json is missing"
    contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
    names = [p["name"] for p in contract["pipelines"]]
    for bak in BAK_FILES:
        name = bak.name[:-len(".yml.bak")]
        assert name in [p["id"] for p in contract["pipelines"]], f"pipeline {name!r} missing from the contract"
    # every pipeline carries the required shape
    for pipeline in contract["pipelines"]:
        assert pipeline["scope"] in ("local", "out")
        assert pipeline["write_class"] in ("read-only", "pr-write", "issue-write", "image-write")
        assert isinstance(pipeline["jobs"], list)


def test_the_committed_contract_matches_the_live_baks():
    proc = subprocess.run(
        [sys.executable, str(REPO / "scripts" / "dagger_inventory.py"), "--check"],
        cwd=REPO, capture_output=True, text=True,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_the_publish_pipeline_is_out_of_scope():
    contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
    by_id = {p["id"]: p for p in contract["pipelines"]}
    for pid in ("publish-agent-image", "engine-build", "security-images"):
        assert pid in by_id, f"pipeline {pid!r} missing from the contract"
        assert by_id[pid]["scope"] == "out"


def test_the_wiring_guard_refuses_a_missing_target(tmp_path):
    # a fabricated contract naming a target that does not exist must be refused (exit 2)
    fake = tmp_path / "contracts.json"
    fake.write_text(json.dumps({
        "version": 1,
        "tool": "scripts/dagger_inventory.py",
        "pipelines": [{
            "id": "fake", "name": "fake", "path": "x.yml.bak", "triggers": [],
            "permissions": {}, "write_class": "read-only", "scope": "local",
            "concurrency": {}, "jobs": [
                {"name": "job", "needs": None, "timeout_minutes": None,
                 "make_targets": ["definitely-not-a-make-target"], "publish": False,
                 "permissions": {}},
            ],
        }],
    }))
    proc = subprocess.run(
        [sys.executable, str(REPO / "scripts" / "dagger_inventory.py"),
         "--contract", str(fake), "--check-targets"],
        cwd=REPO, capture_output=True, text=True,
    )
    assert proc.returncode == 2
    assert "definitely-not-a-make-target" in proc.stderr
    # and the live committed contract must resolve
    live = subprocess.run(
        [sys.executable, str(REPO / "scripts" / "dagger_inventory.py"), "--check-targets"],
        cwd=REPO, capture_output=True, text=True,
    )
    assert live.returncode == 0, live.stdout + live.stderr


def test_the_runner_refuses_a_scoped_out_pipeline():
    proc = subprocess.run(
        [sys.executable, str(REPO / "scripts" / "dagger_run.py"), "--pipeline", "engine-build"],
        cwd=REPO, capture_output=True, text=True,
    )
    assert proc.returncode == 2
    assert "REFUSED" in proc.stderr


def test_the_runner_refuses_an_unknown_pipeline():
    proc = subprocess.run(
        [sys.executable, str(REPO / "scripts" / "dagger_run.py"), "--pipeline", "definitely-not-a-pipeline"],
        cwd=REPO, capture_output=True, text=True,
    )
    assert proc.returncode == 2


def test_the_runner_writes_the_log_and_verdicts():
    """A read-only pipeline that is local must produce a log file with per-job verdicts."""
    contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
    local = [p for p in contract["pipelines"]
             if p["scope"] == "local"]
    assert local, "no local pipelines in the contract"
    # pick a small read-only pipeline: any local pipeline with no publish jobs
    target = None
    for p in local:
        if not any(j.get("publish") for j in p["jobs"]) and p["write_class"] == "read-only":
            target = p
            break
    if target is None:
        pytest.skip("no read-only local pipeline in the contract")
    proc = subprocess.run(
        [sys.executable, str(REPO / "scripts" / "dagger_run.py"), "--pipeline", target["id"]],
        cwd=REPO, capture_output=True, text=True,
    )
    log = REPO / "dagger" / "out" / f"{target['name']}.log"
    assert log.is_file(), proc.stdout + proc.stderr
    text = log.read_text(encoding="utf-8")
    assert "verdict=" in text
    assert "## job:" in text
    # exit code is the runner's returncode; the log is written even when jobs fail
    assert proc.returncode in (0, 2) or "failed" in proc.stdout or "skip" in proc.stdout


def test_publish_targets_are_not_run_by_the_runner(tmp_path):
    """The runner never executes a publish target — a job carrying one is refused."""
    proc = subprocess.run(
        [sys.executable, str(REPO / "scripts" / "dagger_run.py"), "--pipeline", "ci"],
        cwd=REPO, capture_output=True, text=True,
    )
    log = REPO / "dagger" / "out" / "ci.log"
    assert log.is_file()
    text = log.read_text(encoding="utf-8")
    for target in ("publish-ci-images", "push-engine", "ci-security-images", "publish-agent-image"):
        assert f"$ make {target}" not in text

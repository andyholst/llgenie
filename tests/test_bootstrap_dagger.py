"""Bootstrap tests for the pinned Dagger CLI (issue #4).

The bootstrap pins the usable tag version in dagger/module/dagger.json, fetches that exact
version when it is NOT installed on the host (sha256 fail-closed, version read-back), and
proves a container daemon is reachable before a chain can start — `dagger call` hangs with
an opaque engine error when no docker daemon runs. Tests load the script by importlib and
stub the network/subprocess seams: hermetic, so the selection runs inside the dagger unit
stage as well as on the host.
"""
from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "bootstrap_dagger.py"


def _load():
    spec = importlib.util.spec_from_file_location("bootstrap_dagger", SCRIPT)
    assert spec is not None and spec.loader is not None, f"cannot load {SCRIPT}"
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_BS = _load()


def test_the_pin_is_a_usable_tag_version_not_latest():
    manifest = json.loads(_BS.MANIFEST.read_text(encoding="utf-8"))
    ver = _BS.read_pin(_BS.MANIFEST)
    assert manifest["engineVersion"] == f"v{ver}", "the pin is the single source of the version"
    assert ver.count(".") >= 2, "a usable version is a full semver tag, not a floating prefix"


def test_a_missing_manifest_is_fatal_not_silent():
    with pytest.raises(SystemExit):
        _BS.read_pin(REPO / "dagger" / "no-such-manifest.json")


def test_daemon_check_fails_loudly_when_no_docker_cli(monkeypatch, capsys):
    monkeypatch.setattr(_BS.shutil, "which", lambda name: None)
    assert _BS.check_daemon() is False
    err = capsys.readouterr().err
    assert "container daemon" in err and "docker" in err, "the failure names the missing prerequisite"


def test_daemon_check_fails_when_the_daemon_is_down(monkeypatch, capsys):
    monkeypatch.setattr(_BS.shutil, "which", lambda name: "/usr/bin/docker")
    def fake_run(argv, **kw):
        return subprocess.CompletedProcess(argv, 1, "", "Cannot connect to the Docker daemon")
    monkeypatch.setattr(_BS.subprocess, "run", fake_run)
    assert _BS.check_daemon() is False
    assert "unreachable" in capsys.readouterr().err


def test_daemon_check_passes_on_a_reachable_daemon(monkeypatch, capsys):
    monkeypatch.setattr(_BS.shutil, "which", lambda name: "/usr/bin/docker")
    def fake_run(argv, **kw):
        return subprocess.CompletedProcess(argv, 0, "29.10.1\n", "")
    monkeypatch.setattr(_BS.subprocess, "run", fake_run)
    assert _BS.check_daemon() is True
    assert "reachable" in capsys.readouterr().err


def test_doctor_exits_2_when_the_daemon_is_missing(monkeypatch):
    monkeypatch.setattr(_BS, "ensure", lambda version, force=False: "/cached/dagger")
    monkeypatch.setattr(_BS, "check_daemon", lambda: False)
    assert _BS.main(["--doctor"]) == 2


def test_doctor_prints_the_pinned_binary_path_when_ready(monkeypatch, capsys):
    monkeypatch.setattr(_BS, "ensure", lambda version, force=False: "/cached/dagger")
    monkeypatch.setattr(_BS, "check_daemon", lambda: True)
    assert _BS.main(["--doctor"]) == 0
    assert "/cached/dagger" in capsys.readouterr().out


def test_dagger_doctor_is_a_documented_target_and_the_chain_gates_on_it():
    dagger_mk = (REPO / "mk" / "dagger.mk").read_text(encoding="utf-8")
    assert "dagger-doctor: ##" in dagger_mk, "the prerequisite gate is a documented make target"
    assert "bootstrap_dagger.py --doctor" in dagger_mk, "dagger-run/dagger-ci gate on the daemon check, not a bare bootstrap"
    root = (REPO / "Makefile").read_text(encoding="utf-8")
    assert "dagger-doctor" in root, "the target is declared .PHONY in the root Makefile"


def test_the_chain_declares_a_pinned_repo_context():
    """The stages run against a real git clone pinned to the pushed commit (#7): a mounted
    host worktree's .git is a file pointing OUTSIDE the mount, so git ls-files returns 0
    files inside the container."""
    chain = json.loads((REPO / "dagger" / "chains.json").read_text(encoding="utf-8"))
    assert chain.get("repo", {}).get("url"), "the chain declares the repo the clone comes from"
    assert any("git config user.name" in p for p in chain.get("prep", [])), \
        "the clone gets a git identity so scratch commits work inside the container"
    dagger_mk = (REPO / "mk" / "dagger.mk").read_text(encoding="utf-8")
    assert "git rev-parse HEAD" in dagger_mk, "make dagger-ci pins the chain to the commit it pushes"
    index_ts = (REPO / "dagger" / "module" / "src" / "index.ts").read_text(encoding="utf-8")
    assert "git clone" in index_ts and "checkout" in index_ts, \
        "the stage containers clone the repo and check out the pinned commit"

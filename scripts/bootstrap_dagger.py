#!/usr/bin/env python3
"""Install the dagger CLI pinned by dagger/module/dagger.json engineVersion (#4).

Reads the pin from that manifest ("v0.21.12"), reuses an exact-match cached or on-PATH
install after reading its version back (#2932 discipline), otherwise downloads the release
asset plus its published checksums.txt, verifies sha256 before extracting into
~/.cache/tools/dagger/<tag>/bin/, and prints the resolved binary path on stdout.
Idempotent; stdlib only. Exit 0 = usable dagger available at printed path.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
MANIFEST = REPO_ROOT / "dagger" / "module" / "dagger.json"
CACHE_ROOT = Path.home() / ".cache" / "tools" / "dagger"
RELEASE_BASE = "https://github.com/dagger/dagger/releases/download"


def read_pin(manifest: Path) -> str:
    """Return the pinned Dagger version without leading 'v'."""
    try:
        data = json.loads(manifest.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise SystemExit(f"dagger bootstrap: missing manifest {manifest}") from exc
    raw = str(data.get("engineVersion", "")).strip()
    ver = raw.lstrip("vV")
    if not re.fullmatch(r"\d+\.\d+(\.\d+)?([-+.][\w.]+)?", ver):
        raise SystemExit(
            f"dagger bootstrap: malformed engineVersion '{raw}' in {manifest}; expected vX.Y.Z like v0.21.12"
        )
    return ver


def system_names() -> tuple[str, str]:
    machine = platform.machine().lower()
    os_name = {"linux": "linux", "darwin": "Darwin".lower()}[platform.system().lower()] \
        if platform.system().lower() in ("linux", "darwin") else None
    if os_name is None:
        raise SystemExit(f"dagger bootstrap: unsupported OS '{platform.system()}'")
    arch_map = {"x86_64": "amd64", "amd64": "amd64", "arm64": "arm64", "aarch64": "arm64"}
    arch = arch_map.get(machine)
    if arch is None:
        raise SystemExit(f"dagger bootstrap: unsupported architecture '{machine}'")
    return os_name, arch


def http_get(url: str, timeout: int = 60) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "llgenie-dagger-bootstrap"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def installed_version(binary: str | Path) -> str | None:
    """Best-effort dagger version read-back (#2932 discipline).

    Dagger's CLI prints usage on unknown '--version' in some builds and its own
    semver line under the bare 'version' subcommand, so probe both shapes.
    """
    for argv in ([str(binary), "--version"], [str(binary), "version"]):
        try:
            out = subprocess.run(argv, capture_output=True, text=True, timeout=15)
        except (OSError, subprocess.TimeoutExpired):
            continue
        m = re.search(r"\bv?(\d+)\.(\d+)\.(\d+)", out.stdout + out.stderr)
        if m:
            return ".".join(m.groups())
    return None


def verify_sha256(path: Path, archive_name: str, tag: str) -> bool:
    """Check downloaded archive against the release's own published checksums.txt."""
    try:
        sums = http_get(f"{RELEASE_BASE}/{tag}/checksums.txt").decode("utf-8", errors="replace")
    except Exception as exc:  # noqa: BLE001 - network failure must be loud but actionable
        print(f"[bootstrap] ERROR: could not fetch checksums.txt ({exc}); refusing to install unverified", file=sys.stderr)
        return False
    want = next((line.split()[0].lower() for line in sums.splitlines()
                 if len(line.split()) == 2 and line.split()[1] == archive_name), None)
    if want is None:
        print(f"[bootstrap] ERROR: checksums.txt has no entry for {archive_name}", file=sys.stderr)
        return False
    got = hashlib.sha256(path.read_bytes()).hexdigest()
    if got != want:
        print(f"[bootstrap] ERROR: sha256 mismatch for {archive_name}\n"
              f"         want {want}\n         got  {got}", file=sys.stderr)
        return False
    return True


def ensure(version: str, force: bool = False) -> str:
    """Resolve a matching dagger binary path, installing it when absent/mismatched."""
    tag = f"v{version}"
    prefix = CACHE_ROOT / tag
    bin_path = prefix / "bin" / "dagger"

    candidates: list[tuple[str, str]] = []
    found_on_path = shutil.which("dagger")
    if found_on_path:
        candidates.append(("PATH:" + found_on_path, found_on_path))
    if bin_path.exists():
        candidates.append(("cached:" + str(bin_path), str(bin_path)))

    if not force:
        for label, cand in candidates:
            have = installed_version(cand)
            if have == version:
                print(f"[bootstrap] using existing {label} @ {have}", file=sys.stderr)
                return str(Path(cand).resolve())
            print(f"[bootstrap] rejecting {label}: reports {have!r}, need exactly {version}", file=sys.stderr)

    os_name, arch = system_names()
    archive_name = f"dagger_{tag}_{os_name}_{arch}.tar.gz"
    url = f"{RELEASE_BASE}/{tag}/{archive_name}"

    CACHE_ROOT.mkdir(parents=True, exist_ok=True)
    tmpdir = Path(tempfile.mkdtemp(prefix=f"dagger-{tag}-", dir=str(CACHE_ROOT)))
    try:
        archive = tmpdir / archive_name
        print(f"[bootstrap] downloading {url}", file=sys.stderr)
        archive.write_bytes(http_get(url))
        if not verify_sha256(archive, archive_name, tag):
            raise SystemExit("[bootstrap] aborting: integrity verification failed")
        extract_dir = tmpdir / "extract"
        extract_dir.mkdir(parents=True)
        with tarfile.open(archive, "r:gz") as tf:
            member = next((m for m in tf.getmembers()
                           if Path(m.name).name == "dagger"), None)
            if member is None:
                names = [m.name for m in tf.getmembers()]
                raise SystemExit(f"[bootstrap] no 'dagger' executable inside {archive_name}; members={names[:5]}")
            extracted = tf.extractfile(member)
            assert extracted is not None
            new_bin = extract_dir / "dagger"
            new_bin.write_bytes(extracted.read())
        new_bin.chmod(new_bin.stat().st_mode | 0o755)

        reported = installed_version(new_bin)
        if reported != version:
            raise SystemExit(f"[bootstrap] freshly installed binary reports {reported!r}, want {version!r}")

        if prefix.exists():
            shutil.rmtree(prefix)
        prefix.mkdir(parents=True, exist_ok=True)
        final = prefix / "bin"
        final.mkdir(parents=True, exist_ok=True)
        shutil.move(str(new_bin), final / "dagger")
        print(f"[bootstrap] installed {final / 'dagger'} @ {version}", file=sys.stderr)
        return str(final / "dagger")
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


def check_daemon() -> bool:
    """Prove a container daemon is reachable for `dagger call` (issue #4).

    Dagger needs a running docker daemon; with none, `dagger call` hangs and reports
    an opaque engine-connection error. `make dagger-doctor`, `make dagger-run` and
    `make dagger-ci` gate on this so the missing prerequisite is NAMED before a chain
    starts, not discovered as a wedge.
    """
    docker = shutil.which("docker")
    if docker is None:
        print("[bootstrap] ERROR: no docker CLI on PATH; Dagger needs a running container "
              "daemon (docker, or colima providing the docker socket)", file=sys.stderr)
        return False
    try:
        proc = subprocess.run([docker, "info", "--format", "{{.ServerVersion}}"],
                              capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as exc:
        print(f"[bootstrap] ERROR: docker info did not complete ({exc})", file=sys.stderr)
        return False
    if proc.returncode != 0:
        print(f"[bootstrap] ERROR: container daemon unreachable (docker info "
              f"rc={proc.returncode}: {proc.stderr.strip()[:200]}); start docker/colima",
              file=sys.stderr)
        return False
    print(f"[bootstrap] container daemon reachable (docker server {proc.stdout.strip()})",
          file=sys.stderr)
    return True


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--force", action="store_true", help="re-download even if a matching install exists")
    ap.add_argument("--doctor", action="store_true",
                    help="prove a container daemon is reachable after resolving the CLI; exit 2 if not")
    args = ap.parse_args(argv)

    version = read_pin(MANIFEST)
    path = ensure(version, force=args.force)
    if args.doctor and not check_daemon():
        return 2
    print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())

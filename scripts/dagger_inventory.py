#!/usr/bin/env python3
"""Inventory the .github/workflows/*.yml.bak CI pipelines into dagger/contracts.json.

Issue #4 (sub-pattern of trending-local-llms issue #1942). Read-only: no .yml.bak file is ever edited.

Output (dagger/contracts.json) is ONE object per pipeline:

  {
    "version": 1,
    "tool": "scripts/dagger_inventory.py",
    "pipelines": [
      {
        "name": "ci",
        "path": ".github/workflows/ci.yml.bak",
        "triggers": ["pull_request", "push"],
        "permissions": {"contents": "read"},
        "write_class": "read-only",           # read-only | pr-write | issue-write | image-write
        "scope": "local",                     # local | out (out = publish pipelines; never runs in the runner)
        "concurrency": {"group": "...", "cancel_in_progress": false},
        "jobs": [
          {"name": "guard", "needs": null, "timeout_minutes": 10, "make_targets": ["lint"]},
          ...
        ]
      },
      ...
    ]
  }

Usage:
  python3 scripts/dagger_inventory.py --out dagger/contracts.json
  python3 scripts/dagger_inventory.py --check          # exit 1 if the committed contract is stale
  python3 scripts/dagger_inventory.py --check-targets  # exit 2 if a job target is missing from the Makefile
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"
DEFAULT_OUT = ROOT / "dagger" / "contracts.json"

#: Pipelines that must never run in the local runner (DevSecOps): images publish to GHCR —
#: out of scope entirely. Keyed by file stem id, not the prose `name`. Never re-enable these.
OUT_SCOPE = {"publish-agent-image", "engine-build", "security-images"}

#: make targets that publish a GHCR image (or push a tag) — never run in the local runner,
#: never by any pipeline, regardless of flags or write class.
PUBLISH_TARGETS = {"publish-ci-images", "push-engine", "ci-security-images", "publish-agent-image"}

MAKE_TARGET_RE = re.compile(r"\bmake\s+(?:-s\s+|-C\s+\S+\s+)?([a-zA-Z0-9_-]+)")
MAKE_NAMES = re.compile(r"^([a-zA-Z0-9_-]+):", re.MULTILINE)


def load_backend():
    """Import the YAML parser; refuse with a loud error if it is missing."""
    try:
        import yaml
    except ImportError as exc:  # pragma: no cover
        raise SystemExit(
            "dagger_inventory: PyYAML is required to parse .yml.bak workflows "
            "(use the repo's venv python, e.g. ~/llama-gguf-tools/.venv/bin/python3); "
            "without it no inventory can be produced."
        ) from exc
    return yaml


def parse_triggers(doc) -> list[str]:
    # YAML 1.1 parses the bare key `on:` as boolean True (this is the classic
    # gotcha); handle both spellings and the string form.
    on = doc.get("on", doc.get(True))
    if on is None:
        return []
    if isinstance(on, str):
        return [on]
    if isinstance(on, list):
        return [str(t) for t in on]
    triggers = []
    for key in on:
        triggers.append(str(key))
    return triggers


def write_class(permissions: dict) -> str:
    perms = {k: str(v) for k, v in permissions.items()}
    if perms.get("packages") == "write":
        return "image-write"
    if perms.get("pull-requests") == "write" or perms.get("contents") == "write":
        return "pr-write"
    if perms.get("issues") == "write":
        return "issue-write"
    return "read-only"


def job_publish(job: dict) -> bool:
    """A job that publishes a GHCR image, or holds packages: write, is out of scope."""
    perms = job.get("permissions") or {}
    if str(perms.get("packages", "")) == "write":
        return True
    targets = job.get("make_targets") or []
    return any(t in PUBLISH_TARGETS for t in targets)


def pipeline_scope(id_: str, jobs: list[dict]) -> str:
    if id_ in OUT_SCOPE:
        return "out"
    if jobs and all(job_publish(j) for j in jobs):
        return "out"  # pure publish pipeline — nothing to run locally
    return "local"


def pipeline_write_class(jobs: list[dict], top_permissions: dict) -> str:
    for job in jobs:
        if job_publish(job):
            return "image-write"
    for job in jobs:
        perms = job.get("permissions") or {}
        wc = write_class(perms)
        if wc == "image-write":
            return "image-write"
        if wc == "issue-write":
            return "issue-write"
        if wc == "pr-write":
            return "pr-write"
    return write_class(top_permissions)


def make_targets_in_run(run: str) -> list[str]:
    # Comment/prose lines inside a `run:` block are not make calls — drop them
    # ("can make the bot the" in a shell comment is not a target).
    lines = []
    for line in run.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            continue
        lines.append(line)
    return [m.group(1) for m in MAKE_TARGET_RE.finditer("\n".join(lines))]


def parse_pipeline(path: Path, yaml) -> dict:
    text = path.read_text(encoding="utf-8")
    doc = yaml.safe_load(text)
    if not isinstance(doc, dict):
        raise SystemExit(f"dagger_inventory: {path} is not a YAML dict")

    id_ = path.name[:-len(".yml.bak")] if path.name.endswith(".yml.bak") else path.stem
    name = doc.get("name") or id_
    permissions = doc.get("permissions") or {}
    concurrency = doc.get("concurrency") or {}
    triggers = parse_triggers(doc)

    jobs = []
    for job_name, job in (doc.get("jobs") or {}).items():
        if not isinstance(job, dict):
            raise SystemExit(f"dagger_inventory: job {job_name!r} in {path} is not a dict")
        steps = job.get("steps") or []
        targets = []
        for step in steps:
            if not isinstance(step, dict):
                continue
            run = step.get("run")
            if isinstance(run, str):
                targets.extend(make_targets_in_run(run))
        targets = sorted(set(targets))
        needs = job.get("needs")
        if isinstance(needs, list):
            needs = ",".join(str(n) for n in needs)
        timeout = job.get("timeout-minutes")
        if isinstance(timeout, bool):
            timeout = None
        job_permissions = job.get("permissions") or {}
        job = {
            "name": job_name,
            "needs": needs,
            "timeout_minutes": timeout,
            "make_targets": targets,
            "permissions": {str(k): str(v) for k, v in job_permissions.items()},
        }
        job["publish"] = job_publish(job)
        jobs.append(job)

    scope = pipeline_scope(id_, jobs)
    write_class_ = pipeline_write_class(jobs, permissions)

    return {
        "id": id_,
        "name": name,
        "path": str(path.relative_to(ROOT)),
        "triggers": triggers,
        "permissions": {str(k): str(v) for k, v in permissions.items()},
        "write_class": write_class_,
        "scope": scope,
        "concurrency": {
            "group": concurrency.get("group"),
            "cancel_in_progress": concurrency.get("cancel-in-progress"),
        },
        "jobs": jobs,
    }


def build_contract(yaml, bak_dir: Path | None = None) -> dict:
    bak_dir = bak_dir or WORKFLOWS
    baks = sorted(bak_dir.glob("*.yml.bak"))
    pipelines = [parse_pipeline(p, yaml) for p in baks]
    return {
        "version": 1,
        "tool": "scripts/dagger_inventory.py",
        "pipelines": pipelines,
    }


def makefile_targets(repo_root: Path = ROOT) -> set[str]:
    """Target names declared in the Makefile (top-level rules, incl. mk/*.mk)."""
    targets = set()
    for makefile in [repo_root / "Makefile"] + sorted((repo_root / "mk").glob("*.mk")):
        text = makefile.read_text(encoding="utf-8")
        for name in MAKE_NAMES.findall(text):
            if not name.startswith("."):
                targets.add(name)
    return targets


def missing_targets(contract: dict, live: set[str]) -> list[tuple[str, str, str]]:
    """(pipeline, job, missing-target) triples."""
    out = []
    for pipeline in contract.get("pipelines", []):
        if pipeline.get("scope") == "out":
            continue
        for job in pipeline.get("jobs", []):
            if job.get("publish"):
                continue  # publish jobs never run locally; their targets are not contract-checked
            for target in job.get("make_targets", []):
                if target not in live:
                    out.append((pipeline["name"], job["name"], target))
    return out


def render(contract: dict) -> str:
    return json.dumps(contract, indent=2, sort_keys=False) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description="Inventory .yml.bak workflows into dagger/contracts.json")
    ap.add_argument("--out", default=str(DEFAULT_OUT), help="contract path (default: dagger/contracts.json)")
    ap.add_argument("--contract", default=None, help="contract path for read-only checks (default: --out)")
    ap.add_argument("--check", action="store_true", help="exit 1 if the committed contract is stale")
    ap.add_argument("--check-targets", action="store_true", help="exit 2 if any job target is missing from the Makefile")
    args = ap.parse_args()

    yaml = load_backend()
    contract = build_contract(yaml)
    fresh = render(contract)

    out = Path(args.contract or args.out)
    if args.check:
        if out.is_file() and out.read_text(encoding="utf-8") == fresh:
            print(f"dagger_inventory: current ({len(contract['pipelines'])} pipelines)")
            return 0
        if out.is_file():
            print("dagger_inventory: STALE - regenerate with `make dagger-inventory` (diff against .yml.bak live state)")
        else:
            print(f"dagger_inventory: MISSING - {out} does not exist; run `make dagger-inventory`")
        return 1

    if args.check_targets:
        if args.contract:
            try:
                contract = json.loads(Path(args.contract).read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                raise SystemExit(f"dagger_inventory: cannot read contract {args.contract}: {exc}")
        live = makefile_targets()
        missing = missing_targets(contract, live)
        if missing:
            print("dagger_inventory: MISSING make targets (exit 2):", file=sys.stderr)
            for pipeline, job, target in missing:
                print(f"  {pipeline}/{job}: `make {target}` does not exist in the Makefile", file=sys.stderr)
            return 2
        print(f"dagger_inventory: all targets resolve ({len(contract['pipelines'])} pipelines, {sum(len(j['make_targets']) for p in contract['pipelines'] for j in p['jobs'])} job targets)")
        return 0

    if not args.check:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(fresh, encoding="utf-8")
        print(f"dagger_inventory: wrote {out} ({len(contract['pipelines'])} pipelines)")
        return 0

    return 0


if __name__ == "__main__":
    sys.exit(main())

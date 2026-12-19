#!/usr/bin/env python3
"""Local executor for llgenie CI pipelines (issue #4).

Reads dagger/contracts.json (produced by scripts/dagger_inventory.py), executes a pipeline's
steps locally via the Makefile, and writes one machine-readable log file per pipeline —
dagger/out/<pipeline>.log — that an agent posts as a PR comment to verify the PR is green.

Contract:
  - A pipeline with scope `out` (publish pipelines: publish-agent-image, engine-build,
    security-images) is refused with exit 2 — it never runs locally.
  - Jobs with no make targets are local no-ops (owner-by-definition); they print
    `verdict=<pipeline>:<job> skip` and exit 0.
  - Job make targets are run in `needs` order (declaration order, topologically sorted by
    the job list), one subprocess per job, one `make <target>` with `check=` env.
  - write_class != "read-only" jobs are refused unless DAGGER_ALLOW_WRITE=1 is set
    explicitly (publish/merge/comment stay opt-in, never default).
  - Combined output is captured into dagger/out/<pipeline>.log; per-job verdicts are printed
    as `verdict=<pipeline>:<job> <exit-code>` lines.
  - Nothing in the runner publishes images, merges, comments or pushes. The .yml.bak files
    are never edited, and no GitHub workflow is started or re-enabled.

Usage:
  python3 scripts/dagger_run.py --pipeline <name>
  python3 scripts/dagger_run.py --list
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = ROOT / "dagger" / "contracts.json"
OUT_DIR = ROOT / "dagger" / "out"


def load_contract(path: Path) -> dict:
    if not path.is_file():
        raise SystemExit(f"dagger_run: MISSING contract {path} - run `make dagger-inventory` first")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SystemExit(f"dagger_run: contract {path} is not valid JSON: {exc}")


def pipeline_by_name(contract: dict, name: str) -> dict:
    for pipeline in contract.get("pipelines", []):
        if pipeline.get("id") == name or pipeline["name"] == name or pipeline["name"].replace("-", "_") == name:
            return pipeline
    print(f"dagger_run: unknown pipeline {name!r} (see --list)", file=sys.stderr)
    raise SystemExit(2)


def job_write_class(job: dict) -> str:
    if job.get("publish"):
        return "image-write"
    perms = job.get("permissions") or {}
    if str(perms.get("issues", "")) == "write":
        return "issue-write"
    if str(perms.get("pull-requests", "")) == "write" or str(perms.get("contents", "")) == "write":
        return "pr-write"
    if str(perms.get("packages", "")) == "write":
        return "image-write"
    return "read-only"


def order_jobs(pipeline: dict) -> list[dict]:
    jobs = pipeline.get("jobs", [])
    remaining = {j["name"]: j for j in jobs}
    out = []
    while remaining:
        progress = False
        done = {j["name"] for j in out}
        for name, job in list(remaining.items()):
            needs = [n.strip() for n in (job.get("needs") or "").split(",") if n.strip()]
            if all(n in done for n in needs):
                out.append(job)
                del remaining[name]
                progress = True
        if not progress:
            raise SystemExit(
                f"dagger_run: pipeline {pipeline['name']!r} has a dependency cycle among {sorted(remaining)}"
            )
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="Run a pipeline locally via the Makefile")
    ap.add_argument("--pipeline", help="pipeline name (see --list)")
    ap.add_argument("--list", action="store_true", help="list pipelines and their scopes")
    ap.add_argument("--allow-write", action="store_true", help="permit write-class jobs (DAGGER_ALLOW_WRITE=1)")
    args = ap.parse_args()

    contract = load_contract(CONTRACT)
    if args.list:
        for p in contract.get("pipelines", []):
            write_class = p["write_class"]
            jobs = len(p["jobs"])
            print(f"{p.get('id', p['name'])}\tscope={p['scope']}\twrite={write_class}\tjobs={jobs}")
        return 0

    if not args.pipeline:
        ap.error("--pipeline is required (or --list)")

    pipeline = pipeline_by_name(contract, args.pipeline)
    name = pipeline["name"]

    if pipeline["scope"] == "out":
        print(f"dagger_run: REFUSED - pipeline {name!r} is scoped `out` (publish/GHCR); it never runs locally", file=sys.stderr)
        return 2

    allow_write = args.allow_write or (os.environ.get("DAGGER_ALLOW_WRITE") == "1")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    log_file = OUT_DIR / f"{pipeline.get('id', name)}.log"
    print(f"dagger_run: pipeline {name!r} (scope={pipeline['scope']}, write={pipeline['write_class']})")
    print(f"dagger_run: log file: {log_file}")

    rc = 0
    with log_file.open("w", encoding="utf-8") as log:
        log.write(f"# pipeline: {name}\n# id: {pipeline.get('id', name)}\n# contract: {pipeline['path']}\n# write_class: {pipeline['write_class']}\n# scope: {pipeline['scope']}\n\n")
        log.flush()
        for job in order_jobs(pipeline):
            log.write(f"## job: {job['name']}\n")
            log.flush()
            proc_targets = job.get("make_targets", [])
            if job.get("publish"):
                # GHCR publish path — never runs locally, regardless of flags.
                log.write("# publish path (packages: write / publish target) — refused, never runs locally\nverdict=refused_publish\n\n")
                print(f"verdict={name}:{job['name']} refused_publish")
                continue
            if job_write_class(job) != "read-only" and not allow_write:
                log.write(f"# write-class job — refused without DAGGER_ALLOW_WRITE=1 (writes stay opt-in)\nverdict=refused_write\n\n")
                print(f"verdict={name}:{job['name']} refused_write")
                return 2
            if not proc_targets:
                log.write("# no make targets - local no-op\nverdict=skip\n\n")
                print(f"verdict={name}:{job['name']} skip")
                continue
            for target in proc_targets:
                log.write(f"$ make {target}\n")
                log.flush()
                proc = subprocess.run(
                    ["make", target], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT
                )
                log.write(f"# exit={proc.returncode}\n")
                if proc.returncode != 0:
                    log.write(f"verdict={name}:{job['name']} {proc.returncode}\n")
                    print(f"verdict={name}:{job['name']} {proc.returncode}")
                    rc = proc.returncode
                    break
            else:
                log.write(f"verdict={name}:{job['name']} 0\n")
                print(f"verdict={name}:{job['name']} 0")
                continue
            # A failing job skips the remaining jobs of the pipeline (one failing leg, stop).
            log.write(f"# pipeline stops after job {job['name']}\n")
            print(f"dagger_run: pipeline {name!r} failed at job {job['name']!r} (exit {rc})")
            break

    print(f"dagger_run: log written to {log_file}")
    return rc


if __name__ == "__main__":
    sys.exit(main())

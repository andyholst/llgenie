"""Resolve workflow-lane files whether the lane is live or disabled (issue #1).

The disable-fork-pipeline-execution change renamed every lane to ``<name>.yml.bak``
so GitHub discovers zero workflows. The content is byte-identical, so tests that pin
a lane's contract keep their meaning verbatim — they just read the disabled name.
"""
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
WORKFLOWS = REPO / ".github" / "workflows"


def workflow_path(name: str) -> Path:
    live = WORKFLOWS / name
    if live.exists():
        return live
    disabled = WORKFLOWS / (name + ".bak")
    if disabled.exists():
        return disabled
    raise FileNotFoundError(f"no workflow file for {name!r} (live or .bak)")


def workflow_text(name: str) -> str:
    return workflow_path(name).read_text()

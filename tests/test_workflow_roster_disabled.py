"""Issue #1: the discovered workflow roster must stay empty.

GitHub only discovers workflow files ending in ``.yml``/``.yaml``; the
disable-fork-pipeline-execution change renamed every lane to ``.yml.bak`` so
no push, PR event or schedule starts a pipeline from this repository. These
asserts pin that invariant (and the rename-only baseline count of 40) so a
re-enabled workflow is always a deliberate, reviewed act.
"""
from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = REPO_ROOT / ".github" / "workflows"

BASELINE_BAK_COUNT = 40


def test_no_discoverable_workflow_files():
    live = [
        p
        for p in WORKFLOWS.iterdir()
        if p.is_file() and p.suffix in {".yml", ".yaml"}
    ]
    assert live == [], f"workflows re-enabled without a decision: {sorted(p.name for p in live)}"


def test_every_lane_is_a_bak():
    baks = sorted(p.name for p in WORKFLOWS.glob("*.yml.bak"))
    assert len(baks) == BASELINE_BAK_COUNT, (
        f"expected {BASELINE_BAK_COUNT} .yml.bak lanes, found {len(baks)}: {baks}"
    )

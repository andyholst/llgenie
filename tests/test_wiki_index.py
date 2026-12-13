"""The wiki index stub, on-demand render and log (issues #6194, #6905).

Every test builds a fixture corpus in a temp directory: the renderer takes a root, so the gate is
provable without touching the real corpus. Since issue #6905 the committed `agent-wiki/index.md`
is a stable dynamic-reference stub and the full index is a build artifact at
`agent-wiki/.build/index.md` — adding a note never dirties a tracked file.
"""
from __future__ import annotations

import re
import tempfile
from pathlib import Path

from scripts.wiki_index import (TOPICS, STUB, append, build, check, find_violations, log_entries,
                               pages, render_index, report)

NOTE = """# {title}

## What was done
- verified against the spec (issue #{issue})
"""

LOG_SEED = ("# Maintenance log\n\n"
            "- 2026-01-01T00:00:00Z fixture seeded\n")


def _root(pages_spec: list[tuple[str, str, int]], stub: bool = True) -> Path:
    root = Path(tempfile.mkdtemp())
    wiki = root / "agent-wiki"
    wiki.mkdir()
    for stem, title, issue in pages_spec:
        (wiki / f"{stem}.md").write_text(NOTE.format(title=title, issue=issue))
    if stub:
        (wiki / "index.md").write_text(STUB)
        (wiki / "log.md").write_text(LOG_SEED)
    return root


def test_the_render_lists_every_note_with_its_topic_and_refs():
    root = _root([("2026-11-01-engine-params", "engine launch parameters", 12),
                  ("2026-11-02-ci-gate", "the CI gate wiring", 13)])
    text = render_index(root)
    assert "2 active page(s) in 2 topic(s)" in text
    assert "Engines and inference servers (1 page(s))" in text
    assert "[engine launch parameters](2026-11-01-engine-params.md) — 2026-11-01 — #12" in text


def test_build_writes_the_build_path_and_never_touches_the_stub():
    root = _root([("2026-11-01-a", "first record", 1)])
    stub_before = (root / "agent-wiki" / "index.md").read_bytes()
    build(root)
    build_path = root / "agent-wiki" / ".build" / "index.md"
    assert build_path.exists()
    assert "[first record](2026-11-01-a.md)" in build_path.read_text()
    assert (root / "agent-wiki" / "index.md").read_bytes() == stub_before


def test_building_twice_is_byte_identical():
    root = _root([("2026-11-01-a", "first record", 1), ("2026-11-02-b", "second record", 2)])
    build(root)
    build_path = root / "agent-wiki" / ".build" / "index.md"
    first = build_path.read_text()
    build(root)
    assert build_path.read_text() == first


def test_a_missing_stub_is_a_violation():
    root = _root([("2026-11-01-a", "first record", 1)], stub=False)
    problems = find_violations(root)
    assert any(p.startswith("stub-missing") for p in problems)
    assert check(root) == 1


def test_a_corrupted_stub_is_a_violation():
    root = _root([("2026-11-01-a", "first record", 1)])
    (root / "agent-wiki" / "index.md").write_text("# hand-written index\n")
    assert check(root) == 1
    assert any(p.startswith("stub-corrupted") for p in find_violations(root))


def test_a_note_added_after_the_build_leaves_the_tree_clean():
    # The property issue #6905 exists for: the committed index never changes with the corpus,
    # so a PR that adds a record carries no re-rendered index and no rebase conflict.
    root = _root([("2026-11-01-a", "first record", 1)])
    build(root)
    (root / "agent-wiki" / "2026-11-05-z.md").write_text(NOTE.format(title="new record", issue=9))
    assert find_violations(root) == []
    assert check(root) == 0
    build(root)
    assert "[new record](2026-11-05-z.md)" in (root / "agent-wiki" / ".build" / "index.md").read_text()


def test_a_deleted_page_never_dirties_the_tree():
    root = _root([("2026-11-01-a", "first record", 1), ("2026-11-02-b", "second record", 2)])
    build(root)
    (root / "agent-wiki" / "2026-11-02-b.md").unlink()
    assert find_violations(root) == []
    assert check(root) == 0


def test_a_note_without_a_heading_is_still_indexed_by_its_stem():
    root = Path(tempfile.mkdtemp())
    wiki = root / "agent-wiki"
    wiki.mkdir()
    (wiki / "2026-11-03-bare.md").write_text("no heading here, only issue #7\n")
    (wiki / "index.md").write_text(STUB)
    (wiki / "log.md").write_text(LOG_SEED)
    build(root)
    text = render_index(root)
    assert "[2026-11-03-bare](2026-11-03-bare.md)" in text
    assert check(root) == 0


def test_report_prints_and_never_fails_even_with_defects():
    root = _root([("2026-11-01-a", "first record", 1)], stub=False)
    assert report(root) == 0
    assert check(root) == 1


def test_build_seeds_the_log_and_append_is_the_only_entry_path():
    root = _root([("2026-11-01-a", "first record", 1)], stub=False)
    build(root)  # seeds the log header; the build adds no dated entry (issue #6905)
    assert log_entries(root) == []
    assert append("merged 3 duplicate stems", root) == 0
    entries = log_entries(root)
    assert len(entries) == 1
    assert re.match(r"^- \d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z merged 3 duplicate stems$", entries[-1])
    assert append("", root) == 2


def test_entity_and_archive_pages_are_sections_not_notes():
    root = _root([("2026-11-01-a", "first record", 1)])
    (root / "agent-wiki" / "entities").mkdir()
    (root / "agent-wiki" / "entities" / "registry-gate.md").write_text("# registry gate\n\nsee #5\n")
    (root / "agent-wiki" / "_archive").mkdir()
    (root / "agent-wiki" / "_archive" / "2026-01-01-old.md").write_text("# old decision\n\nsee #6\n")
    build(root)
    text = render_index(root)
    assert "## Entities (1 page(s))" in text
    assert "## Archived (1 page(s))" in text
    assert "entities/registry-gate.md" in text
    assert len(pages(root)) == 1
    assert check(root) == 0


def test_topics_cover_the_corpus_without_a_default_bucket_for_domain_notes():
    root = _root([("2026-11-01-a", "engine launch parameters for llama.cpp", 1),
                  ("2026-11-02-b", "the registry sync gate", 2),
                  ("2026-11-03-c", "SOUL file length", 3)])
    by_topic = {p["topic"] for p in pages(root)}
    assert by_topic == {"Engines and inference servers",
                        "Registry, models and quantization",
                        "Agent instructions and profiles"}
    assert all(name in {name_ for name_, _ in TOPICS} for name in by_topic)

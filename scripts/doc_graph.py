#!/usr/bin/env python3
"""Does every reference document under `docs/` reach the architecture map? (issue #6214)

`docs/` is the reference set a reviewer reads: the architecture map, the engine build rule, the
bot catalog, the fleet SOP, the scan pipeline, the scanner images, the supply-chain pins, the
dependency policy, the testing contract, the vision. Nothing enforced that they are *connected*.
Measured 2026-12-07 on `origin/main` `2ef29b02c`, 9 of the 11 documents are unreachable from
`docs/ARCHITECTURE.md` — the map names them in backticks, so a reader can see the names but cannot
click them, and a doc nobody links to is invisible to every gate that walks the map.

  doc_graph.py report    print the graph: every document, its inbound and outbound links, and the
                         documents unreachable from the root. A report prints and never blocks.
  doc_graph.py check     exit 1 when a document is unreachable from `docs/ARCHITECTURE.md`, or when
                         a markdown link inside a document resolves to a file the repository has not.

One definition of an edge, no guessing:

- a **document** is every `docs/**/*.md` except `docs/changes.d/` — those fragments are one-row
  index entries rendered into `CHANGES.md` by `make changes-index`, not reference pages;
- a **link** is a markdown `[text](target)`; an `http(s)://` or `mailto:` target is not an edge;
- an **anchor** (`[text](#heading)`, or `[text](page.md#heading)`) is checked against the headings
  of the file it names: a heading that moved breaks the link, and the gate says so;
- a relative target resolves against the **repository root** first and the document's own directory
  second, because docs pages are written both ways (`docs/SCANS.md` links `[SCANNERS](SCANNERS.md)`
  while `docs/ENGINES.md` links `[skills/engines/README.md](skills/engines/README.md)`);
- a target that resolves to another document is an edge; one that resolves to some other tracked
  file is a pointer the gate only checks exists; one that resolves to nothing is a finding;
- reachability is the transitive closure of the links out of `docs/ARCHITECTURE.md`.

Stdlib only.
"""
from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DOC_DIR = "docs"
ROOT_DOC = "docs/ARCHITECTURE.md"
#: The change-index fragments are rows, not pages: they exist to be rendered into CHANGES.md.
SKIP_DIRS = {"changes.d"}
#: A document with fewer inbound links than this floor is sparse: reachable, but one
#: rewrite away from being an orphan again (issue #6492). The root map is excluded by
#: definition - nothing links into the map from inside the map.
SPARSE_FLOOR = 2
#: The shrink-only ratchet file: the committed census of sparse documents.
BASELINE_REL = "data/docs-graph-baseline.json"

#: A markdown inline link. Nesting and titles are rare in this corpus; the target is everything
#: up to the closing paren, and an anchor is not part of the path.
LINK_RE = re.compile(r"\[([^\]]*)\]\(([^)]+)\)")
#: A heading, and the slug GitHub builds from it: lowercase, punctuation gone, spaces become
#: hyphens. `[Text](#the-heading)` is a link too, and a heading that moved breaks it silently.
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*$", re.MULTILINE)
EXTERNAL = ("http://", "https://", "mailto:", "ftp://")


def slug(title: str) -> str:
    """GitHub's anchor for a heading: lowercase, punctuation gone, spaces become hyphens."""
    return re.sub(r"[^a-z0-9 -]", "", title.strip().lower()).replace(" ", "-")


def heading_slugs(text: str) -> set[str]:
    """The anchors a document offers."""
    return {slug(title) for _hashes, title in HEADING_RE.findall(text)}


def documents(root: Path) -> list[str]:
    """Every reference document under docs/, sorted, excluding the changes.d fragments."""
    docs = []
    for path in sorted((root / DOC_DIR).rglob("*.md")):
        rel = path.relative_to(root).as_posix()
        if any(part in SKIP_DIRS for part in rel.split("/")[:-1]):
            continue
        docs.append(rel)
    return docs


def _resolve(doc: str, target: str, root: Path) -> str | None:
    """Where a link's path lands: a repo-relative path, or None if nothing matches."""
    if target.startswith(EXTERNAL):
        return "external"
    path = target.partition("#")[0].strip()
    if not path:
        return "anchor"
    for candidate in (root / path, (root / doc).parent / path):
        resolved = candidate.resolve()
        if resolved.is_file():
            try:
                return resolved.relative_to(root).as_posix()
            except ValueError:
                return resolved.as_posix()
    return None


def broken_links(root: Path) -> list[tuple[str, str, str]]:
    """Every (document, link text, target) whose file or heading the repository does not have."""
    found = []
    for doc in documents(root):
        text = (root / doc).read_text(encoding="utf-8")
        own = heading_slugs(text)
        for link_text, raw in LINK_RE.findall(text):
            if raw.startswith(EXTERNAL):
                continue
            path, _, anchor = raw.partition("#")
            if not path.strip():
                if anchor and slug(anchor) not in own:
                    found.append((doc, link_text, raw))
                continue
            hit = _resolve(doc, raw, root)
            if hit is None:
                found.append((doc, link_text, raw))
            elif anchor and hit.endswith(".md"):
                if slug(anchor) not in heading_slugs((root / hit).read_text(encoding="utf-8")):
                    found.append((doc, link_text, raw))
    return found


def graph(root: Path) -> dict[str, set[str]]:
    """Outbound document-to-document edges, keyed by the source document."""
    nodes = set(documents(root))
    edges: dict[str, set[str]] = {doc: set() for doc in nodes}
    for doc in nodes:
        for _text, raw in LINK_RE.findall((root / doc).read_text(encoding="utf-8")):
            hit = _resolve(doc, raw, root)
            if hit in nodes and hit != doc:
                edges[doc].add(hit)
    return edges


def reachable_from(root: Path, start: str = ROOT_DOC) -> set[str]:
    """The transitive closure of links starting at the architecture map."""
    edges = graph(root)
    if start not in edges:
        return set()
    seen = {start}
    stack = [start]
    while stack:
        for target in edges[stack.pop()]:
            if target not in seen:
                seen.add(target)
                stack.append(target)
    return seen


def inbound(root: Path) -> dict[str, list[str]]:
    edges = graph(root)
    links: dict[str, list[str]] = {doc: [] for doc in edges}
    for source, targets in edges.items():
        for target in targets:
            links[target].append(source)
    return {doc: sorted(sources) for doc, sources in links.items()}


def violations(root: Path) -> list[str]:
    """The findings this gate fails on: an orphan document or a link to a file that is not there."""
    findings = []
    nodes = documents(root)
    if ROOT_DOC not in nodes:
        return [f"{ROOT_DOC} does not exist - the map the whole docs graph is rooted at is gone"]
    reached = reachable_from(root)
    for doc in nodes:
        if doc not in reached:
            findings.append(
                f"unreachable: {doc} is not linked from {ROOT_DOC} - add a markdown link to it "
                "from the map or from a page the map reaches (issue #6214)"
            )
    for doc, text, target in broken_links(root):
        findings.append(f"broken link: {doc} links [{text}]({target}), which the repository does not have")
    return findings


def sparse_documents(root: Path) -> set[str]:
    """Reference documents (the root map excepted) with fewer than SPARSE_FLOOR inbound links."""
    links = inbound(root)
    return {doc for doc in links if doc != ROOT_DOC and len(links[doc]) < SPARSE_FLOOR}


def baseline_path(root: Path) -> Path:
    return root / BASELINE_REL


def cmd_baseline(root: Path) -> int:
    """Seed or refresh the shrink-only census of sparse documents (issue #6492)."""
    path = baseline_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({
        "sparse_documents": sorted(sparse_documents(root)),
        "floor": SPARSE_FLOOR,
        "measured_at": datetime.date.today().isoformat(),
        "note": "shrink-only ratchet: link a sparse page up and refresh in the same lane; "
                "letting a page drop below the floor reddens the lane (issue #6492)",
    }, indent=2) + "\n")
    print(f"[docs-graph-baseline] seeded {len(sparse_documents(root))} sparse document(s) "
          f"at {BASELINE_REL}")
    return 0


def ratchet_findings(root: Path) -> list[str]:
    """The density-ratchet findings: a page fell below the floor, or improved past it
    without the same lane refreshing the baseline (issue #6492)."""
    path = baseline_path(root)
    if not path.is_file():
        return [f"baseline missing: {BASELINE_REL} is not committed - seed it with "
                "`make docs-graph-baseline` (issue #6492)"]
    try:
        recorded = set(json.loads(path.read_text())["sparse_documents"])
    except (ValueError, KeyError) as exc:
        return [f"baseline unreadable: {BASELINE_REL}: {exc}"]
    now = sparse_documents(root)
    findings = []
    for doc in sorted(now - recorded):
        findings.append(f"density: {doc} fell to fewer than {SPARSE_FLOOR} inbound links "
                        f"(was at or above the floor in {BASELINE_REL}) - add a second link "
                        "from a page the map reaches, or this lane just thinned the "
                        "reference set (issue #6492)")
    for doc in sorted(recorded - now):
        findings.append(f"density: {doc} now has {SPARSE_FLOOR}+ inbound links - the ratchet "
                        f"improved; refresh {BASELINE_REL} with `make docs-graph-baseline` "
                        "in the same lane so the census describes reality in both directions "
                        "(issue #6492)")
    return findings


def cmd_report(root: Path) -> int:
    nodes = documents(root)
    edges = graph(root)
    links = inbound(root)
    reached = reachable_from(root)
    print(f"[docs-graph] {len(nodes)} document(s), rooted at {ROOT_DOC}")
    for doc in nodes:
        arrow = "" if doc in reached else "  UNREACHABLE"
        print(f"  {doc}: in={len(links[doc])} out={len(edges[doc])} -> "
              f"{', '.join(sorted(edges[doc])) or 'none'}{arrow}")
    orphans = sorted(set(nodes) - reached)
    print(f"[docs-graph] reachable from {ROOT_DOC}: {len(reached)} of {len(nodes)}; "
          f"unreachable: {', '.join(orphans) or 'none'}")
    broken = broken_links(root)
    print(f"[docs-graph] broken links: {len(broken)}")
    for doc, text, target in broken:
        print(f"  {doc}: [{text}]({target})")
    sparse = sorted(sparse_documents(root))
    base = json.loads(baseline_path(root).read_text())["sparse_documents"] if baseline_path(root).is_file() else []
    print(f"[docs-graph] sparse (in<{SPARSE_FLOOR}): {len(sparse)} - {', '.join(sparse) or 'none'} "
          f"(baseline holds {len(base)})")
    return 0


def cmd_check(root: Path) -> int:
    findings = violations(root) + ratchet_findings(root)
    if findings:
        print(f"[docs-graph] {len(findings)} violation(s):")
        for finding in findings:
            print(f"  {finding}")
        return 1
    nodes = documents(root)
    links = inbound(root)
    thin = min(nodes, key=lambda doc: (len(links[doc]), doc))
    print(f"[docs-graph] OK - {len(nodes)} document(s) reachable from {ROOT_DOC}, no broken link, "
          f"the sparse set matches {BASELINE_REL}; the thinest page is {thin} with "
          f"{len(links[thin])} inbound link(s)")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="The docs/ link graph (issue #6214).")
    ap.add_argument("command", choices=("report", "check", "baseline"))
    ap.add_argument("--root", default=None, help="repository root (default: this checkout)")
    a = ap.parse_args(argv)
    root = Path(a.root) if a.root else REPO
    if a.command == "report":
        return cmd_report(root)
    if a.command == "baseline":
        return cmd_baseline(root)
    return cmd_check(root)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

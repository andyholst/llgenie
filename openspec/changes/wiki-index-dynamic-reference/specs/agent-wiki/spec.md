## ADDED Requirements

### Requirement: The wiki index is a dynamic reference, not a committed render

`agent-wiki/index.md` SHALL be a small, stable stub that names the generator (`make
wiki-index-build`), the on-demand render path (`agent-wiki/.build/index.md`, gitignored) and the
gate. It SHALL NOT carry a page list or a census, and adding a wiki record SHALL NOT modify it.

#### Scenario: A note is added to the corpus

- **Given** a tree whose `agent-wiki/index.md` is the intact stub
- **When** a new dated record is added and `make wiki-index-build` runs
- **Then** `agent-wiki/index.md` and `agent-wiki/log.md` are unchanged (`git status --short` clean
  for both), the full render exists at `agent-wiki/.build/index.md`, and the render names the new
  record

#### Scenario: The stub is corrupted

- **Given** a tree whose `agent-wiki/index.md` differs from the script's `STUB` constant
- **When** `make check-wiki-index` runs
- **Then** the gate exits non-zero and names the stub violation

### Requirement: The wiki index build renders on demand and never dirties tracked files

`make wiki-index-build` SHALL render the full index to `agent-wiki/.build/index.md` (gitignored),
SHALL NOT append to `agent-wiki/log.md`, and SHALL exit 0. `wiki-log-append` SHALL remain the only
way a dated line reaches the log.

#### Scenario: Build twice

- **Given** a corpus that builds cleanly
- **When** `make wiki-index-build` runs twice
- **Then** both runs exit 0, `agent-wiki/.build/index.md` is byte-identical between them, and no
  tracked file changes

### Requirement: The wiki index gate checks buildability, not committed bytes

`make check-wiki-index` SHALL exit 0 on a tree with an intact stub and a cleanly building corpus,
and SHALL exit non-zero when the stub is corrupted, the render misses a page on disk, or the render
links a page that is gone. It SHALL NOT compare a committed render against the corpus.

#### Scenario: A page is deleted from the corpus

- **Given** a tree whose stub is intact and whose committed render listed the page
- **When** the page is deleted and `make check-wiki-index` runs
- **Then** the gate exits 0 — the stub lists no pages, and the render simply no longer names the
  deleted page

# wiki-lookup-build-dir-denominator

## MODIFIED Requirements

### Requirement: the note denominator counts notes, not build artifacts
The `check-wiki-lookup` gate's note count SHALL ignore any path component starting with `.` under the
wiki root, so a rendered `agent-wiki/.build/` artifact cannot change the denominator.

#### Scenario: rendered index does not red the lookup gate
- **WHEN** `agent-wiki/.build/index.md` exists on disk and the committed graph is current for the real notes
- **THEN** `make check-wiki-lookup` exits 0

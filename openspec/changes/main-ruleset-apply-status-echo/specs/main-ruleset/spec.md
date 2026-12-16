# main-ruleset Specification (delta)

## MODIFIED Requirements

### Requirement: the apply reports its verdict from the platform response
The apply subcommand's success line names the rules the platform returned. The shell exit
code is never presented as an HTTP status.

#### Scenario: a successful apply echoes the live rules
- **Given** the stubbed API returns a ruleset JSON with three rule types
- **When** the apply sends the PUT
- **Then** the reported line contains `OK`, the three rule types, and not the string `HTTP 0`

#### Scenario: a failed apply raises with the exit code
- **Given** the stubbed API exits non-zero
- **When** the apply sends the PUT
- **Then** a `RuntimeError` naming that exit code is raised

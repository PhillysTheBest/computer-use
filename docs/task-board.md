# Task board

States: BACKLOG -> READY -> IN_PROGRESS -> REVIEW -> CI -> MERGED -> VERIFIED (plus BLOCKED, CHANGES_REQUESTED). Only the lead resolves cross-agent blockers or reassigns ownership.

| ID | Title | Owner | State | Depends on | Owned paths |
|---|---|---|---|---|---|

## Task template

```markdown
## TASK-XXX: Short title
- Status: READY
- Owner:
- Branch: `agent/task-xxx-short-name` (or `<issue#>-<slug>`)
- Priority: P0 / P1 / P2
- Depends on:
- Owned paths:
- Do not edit: `contracts/`, paths owned by others

### Goal
### Context
### Contract
### Acceptance criteria
- [ ]
### Tests to add or update
### Deliverables
- [ ] Implementation  - [ ] Tests  - [ ] PR description  - [ ] Commands run and observed results  - [ ] Known limitations
### Stop conditions
When to stop and ask the lead rather than invent a cross-cutting change.
```

## Completion report (post on the board)
What changed, files changed, tests run with actual outcomes, contract changes, open bugs, ready for review?

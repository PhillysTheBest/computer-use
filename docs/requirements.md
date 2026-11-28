# Requirements

Drawn from `docs/project-one-pager.md` and `docs/task-board.md`. Status as of 14:30. Evidence is on the board (issue #7) and in the PRs.

## Must have (smallest complete workflow that answers the brief)
| Requirement | Status | Evidence |
|---|---|---|
| An H agent fills our test form from the fact list, with its traps (pointer-only date picker, unlabelled button) | done | live run 99bf3d0a, 8/8 fields |
| One spoken line per step (at most 12 words), also shown in the on-screen log | done | PR #30, #35 (ElevenLabs or browser speech) |
| A field not in the CV makes the agent ask the user and wait (`ask_user`) | done | live run: right_to_work asked, answered "yes" |
| Nothing in `not_claimed` is typed. Every field record has a source (fact id, user, blank) | done | skill rule; receipt sources; PR #43 adds the CV line and "not claimed" |
| Space pauses, Esc cancels, Enter approves | done | live pause 12 s; cancel test 6429edda. Early-cancel gap open (P1) |
| Approval bound to the exact page (URL plus field values), single use, voided by any change | done | gate tests; #19 tamper pass (session 49d5c630) |
| Submit refused without a matching approval | done | `/api/submit-allowed`, 403 on `/api/submission` |
| A separate read-only verifier session reads the confirmation and issues a receipt (field, value, source, checked, replay link) | done | VA-PSYSVV 8/8 checked; #19: 3 runs in a row VA-OK16HN, VA-8BHLU0, VA-GDSRGJ |
| Three clean runs in a row | done (isolated QA build) | #19 QA, Young's Codex |

## Should have
| Requirement | Status |
|---|---|
| Live view of the agent's screen in the dashboard | done (PR #35, `screen` events) |
| The approval panel shows the review page's real values | done (PR #40) |
| Esc during verification also stops the verifier's H session | done (PR #39) |
| Esc before the browser boots stops the H session | PR #54 (P1) |
| A one-command start (`uvicorn` plus tunnel plus `PUBLIC_BASE_URL`) | PR #38 |

## Could have (not started until the MVP works end to end)
| Requirement | Status |
|---|---|
| Job-URL input: fill one real public form, stop before submit (T14, #22) | in progress (P1 filler); the gate side is PR #41 |
| Speech-to-text answers to questions (T14) | not started |
| Save a told-by-you answer as a new fact, only after approval | not started |

## Out of scope
- Submitting real applications. The demo uses a fake CV only.
- Logins, account creation, CAPTCHAs, and LinkedIn automation.
- Cover-letter writing, job search, interview practice, and role scoring.

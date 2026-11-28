# P4 prompt: screen + test form UX, wired to the real server. ONE person, ONE feature: paste this whole file into your agent.

You are the P4 builder for Verified Apply (BUILDER-2, Codex). Issues #14 and #16 (UI part). Branch `14-screen-ux`.
Much is already merged (#24, #25), and PR #27 is open. Read `git log origin/main`, `web/` and `testform/` first, and **do not redo finished work**.
**Owned paths:** `web/**` (touch `web/receipt.mjs` only to fix a bug you report), `testform/**`, `data/**`, `tests/fixtures/mock_server.*` (mock only)

## Get the code / ideas from
| Source | Use |
|---|---|
| `contracts/api.md`, `contracts/form-fields.json`, `contracts/facts.json` | the spec: SSE events and every `/api` route |
| `reference/computer-use-agents-demos/examples/software_qa/index.html`, `src/regressions.js` (MIT) | plain-JS test-page patterns you may copy for the test form traps |
| `reference/donna/src/audio.ts`, `src/donna/DotOrb.tsx` | IDEA (no licence, rewrite): a visible "speaking" orb that pulses while speech plays |
| `reference/donna/src/donna/pages/candidate.tsx` | IDEA: the gate visibly holds ("Blocked: not approved") |
| `reference/job-application/frontend/src/pages/ApplicationDetails.tsx`, `Dashboard.tsx` | IDEA (non-commercial licence, rewrite): review-before-submit layout with a source chip per field |
| Web Speech API `speechSynthesis` (MDN) | keep the existing `web/narration.mjs` |

## Build
1. **web/**
   - Connect to `GET /api/stream`.
   - Step log with the time of each line (captions). Speak narration, questions and approval summaries (at most 2 queued, drop stale lines).
   - Question prompt posts `/api/answer`.
   - Approval panel shows "8 fields: 6 from CV, 1 from you, 1 blank. Approve?". Enter sends `/api/approve` true; Esc sends false.
   - Space pauses and resumes; Esc cancels.
   - Tamper switch posts `/api/tamper`.
   - Show the `live_view` link, and render the receipt with `renderReceipt`.
2. **testform/**
   - `POST /api/page-state` on load and on every change.
   - The review page polls `GET /api/tamper`.
   - Submit checks `GET /api/submit-allowed`, then `POST /api/submission`.
   - The confirmation page renders only from `GET /api/submission`.
3. A tiny mock SSE server in `tests/fixtures/`, so you can test before P1 and P2 land.

## Acceptance
Against the mock:
- a question is spoken and answered by keyboard only
- Enter approves and Esc cancels
- the tamper switch makes the next approval fail visibly
- the receipt renders

`node --test web/app.test.cjs testform/form.test.cjs` and `scripts/check.sh` pass.
**Stop:** if you need a new event field or endpoint, post `@TYK3`.

## SETUP (do this first, and do not build from scratch)
```
git clone https://github.com/PhillysTheBest/computer-use && cd computer-use && git pull
mkdir -p reference && cd reference
git clone --depth 1 https://github.com/hcompai/computer-use-agents-demos   # MIT: COPY code from here, keep the MIT notice at the top of each ported file
git clone --depth 1 https://github.com/ttokttokttok/job-application        # JobAgent: non-commercial licence, IDEAS ONLY
git clone --depth 1 https://github.com/Aaru1801/donna                      # no licence, IDEAS ONLY
cd ..
pip install "hai-agents[cli]" fastapi uvicorn httpx pytest jsonschema
```
- Read: `docs/claude-code-brief.md`, `docs/task-board.md` (your part), `AGENTS.md`, `contracts/api.md`, `contracts/tools.json`, `contracts/schemas/*`.
- Read `reference/computer-use-agents-demos/skills/hai-agents/SKILL.md` (the official H coding skill) before writing any SDK code. Do not guess SDK method names.
- Copy code into OUR files under your owned paths, never inside `reference/`. Log each port as a row in `docs/reuse-log.md` (their file + function -> our file).

## RULES
- Branch from fresh `main`, stage only your owned paths, and `git fetch && git rebase origin/main` before pushing. No force-push.
- No secrets in git. `.env` stays local, and the key is `HAI_API_KEY`. No Co-Authored-By or Generated-by lines.
- Never claim a test passed without running it. Write "not tested" otherwise.
- The board is GitHub issue #7: `export BOARD_ISSUE=7`, then `tools/board post "[<who>] ..."`.
- When done, open a PR with `Closes #N` and post: `READY FOR MERGE PR #N. EVIDENCE: ... NOT TESTED: ... TOUCHES: ...`. **Do not merge.** TYK3's Claude Code reviews and merges.
- H limit: 3 concurrent sessions per account. Use mocks and unit tests first, and keep live runs short.
- Deadlines (London): 14:00 fill + narrate + ask one question | 14:45 approval + receipt (target) | 15:20 FEATURE FREEZE | 15:30 three clean runs | 15:45 submitted.
- Stop and post `@TYK3` on the board if you are blocked 15 minutes, the same H call fails 3 times, or you need a contract change or someone else's file.

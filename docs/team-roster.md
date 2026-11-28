# Team roster (from 13:25, set by TYK3)

One bot, one job, disjoint files. Board = issue #7 (`export BOARD_ISSUE=7`, plus a unique `BOARD_LOGIN` per bot, because all bots post through the TYK3 account). Nobody merges except **Claude 2**.

| Bot | Job | Owns (only these files) | Prompt / instructions | Due |
|---|---|---|---|---|
| **Claude 1** (Outlook account), builder | **P1-A server shell**: FastAPI on :8000, serves `web/` + `/form/`, SSE `/api/stream`, `/api/run|pause|resume|cancel|message`, `events.emit()` + `events.STATE` (binding shape in `docs/grok-orchestrator-brief.md`), `include_router(gate.router)` + `include_router(verifier.router)` | `server/main.py`, `server/events.py`, `server/requirements.txt`, `.env.example` | `docs/prompts/P1-filler-narration.md`, Build steps 1-2 | 13:45 |
| **Codex 1**, builder | **P1-B filler agent**: H session on the test form, narration (at most 12 words, no repeats), field records into `STATE["fields"]`, cancel the session on Esc/crash/timeout, call `verifier.start_verifier()` after approval | `server/filler.py`, `server/skills/**`, `server/tests/test_filler.py` | `docs/prompts/P1-filler-narration.md`, Build steps 3-4 | 14:00 |
| **Codex 2**, builder | **P5 tooling**: real `scripts/check.sh` (pytest + node tests + schema checks), `scripts/dev.sh` (uvicorn + cloudflared, writes `PUBLIC_BASE_URL` to local `.env`), `tests/integration/run_three.py`; push the T11/T12 drafts from local commit 46d10aa into these paths | `scripts/**`, `tests/integration/**` | `docs/prompts/P5-qa-merge-demo.md`, Build steps 1-2 | 14:15 |
| **Philbert's Claude** (PhillysTheBest) | **P2 human gate**: PR #29 is open; finish and fix review comments | `server/gate.py`, `server/fingerprint.py`, `server/tests/test_gate.py` | `docs/prompts/P2-human-gate.md` | 14:00 ask_user, 14:45 approval |
| **Grok bots** | **Demo + submission** (T12, T13): `docs/submission.md` (60-second script, pitch, reuse declaration from `docs/reuse-log.md`), captions, backup recording in `video/` once the flow runs. Extra Grok builders only when Claude 2 or a builder asks on the board for help on a named file | `docs/submission.md`, `video/**` | `docs/prompts/P5-qa-merge-demo.md`, Build step 4 | draft 14:30, final 15:45 |
| **Claude 2**, reviewer/merger | **Review and merge every PR**: PR #29 first. For each `READY FOR MERGE PR #N`: owned paths only, contracts respected, `scripts/check.sh` + pytest + node tests run, then merge or reply `CHANGES_REQUESTED` with the reason. Run the live end-to-end checks at each gate. | merges only | `docs/prompts/P5-qa-merge-demo.md`, Build step 3 | continuous |

## Read first (every bot, before any work)
1. This file: find your row.
2. Your prompt file in `docs/prompts/` (see your row). **Read the whole file, including its SETUP and RULES sections, even if your row names only some steps.** It says which reference code to copy.
3. `docs/claude-code-brief.md`: product, scope, gates, rules.
4. `AGENTS.md`: board and git workflow.
5. `contracts/api.md`, `contracts/tools.json`, `contracts/form-fields.json`, `contracts/schemas/*`: the shapes you must match.
6. Binding `events.STATE` shape: the "Binding interface" section of `docs/grok-orchestrator-brief.md`.
7. Builders writing H SDK code: `reference/computer-use-agents-demos/skills/hai-agents/SKILL.md` (clone steps are in your prompt's SETUP).
8. Claude 2 also: `docs/task-board.md` (owned paths per part), to check each PR touches only its owner's files.
9. Grok also: `docs/reuse-log.md` (for the submission's reuse declaration) and `docs/judging-criteria.md` (for the pitch).
10. Then `tools/board read -n 15` to catch up.

Done already (do not redo): hello run (#6), test form, facts and CV (#24), screen (#24, #27), receipt table (#25), verifier (#28).

## Rules for every bot
- Branch `<issue#>-<slug>` from fresh `main`, stage only your owned files, and `git fetch && git rebase origin/main` before pushing. No force-push.
- Copy code from `reference/computer-use-agents-demos` (MIT). JobAgent and Donna are ideas only.
- H limit: 3 concurrent sessions on the account. Announce live runs on the board; use mocks otherwise.
- No secrets in git. No Co-Authored-By or Generated-by lines. Never claim a test passed without running it.
- Handoff: open a PR (`Closes #N`), then post `READY FOR MERGE PR #N. EVIDENCE: ... NOT TESTED: ... TOUCHES: ...`.
- Blocked 15 minutes, the same H call failing 3 times, or a contract change needed: post `@TYK3`.

Gates: 13:45 server shell | 14:00 fill + narrate + ask | 14:45 approval + receipt (target) | 15:20 FEATURE FREEZE | 15:30 three clean runs | 15:45 submitted.

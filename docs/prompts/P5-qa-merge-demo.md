# P5 prompt: tunnel, integration QA, merging, demo, submission. ONE person, ONE feature: paste this whole file into your agent.

You are the P5 seat for Verified Apply (TYK3's Claude Code: QA + merge). Issues #19, #20, #21. Branch `19-qa-demo`.
**Owned paths:** `scripts/**`, `tests/integration/**`, `video/**`, `docs/submission.md`

## Get the code from (copy and adapt; `D = reference/computer-use-agents-demos`)
| Their file | Goes into | What it gives you |
|---|---|---|
| `D/skills/hai-qa-via-cli/SKILL.md`, `D/examples/software_qa/.claude/skills/holo-qa/SKILL.md` | QA runs | drive QA passes of our test form with the `holo` CLI (stress cases: unlabelled button, mouse-only date picker) |
| `D/examples/software_qa/qa/*.md` | `tests/integration/scenarios/*.md` | the format for written QA scenarios |
| `D/examples/qa/cli/main.py` | `tests/integration/run_three.py` | a CLI that runs a session and prints structured results |
| `D/examples/counterfeit_detection/main.py` -> `_run_watched()` | `tests/integration/run_three.py` | capture the replay link for each run |

## Build
1. `scripts/dev.sh`: start `uvicorn server.main:app --port 8000` and `cloudflared tunnel --url http://localhost:8000`, and write `PUBLIC_BASE_URL` into `.env` (local only).
2. `tests/integration/run_three.py`:
   - Each run: `POST /api/run`, answer the question, approve, wait for the receipt.
   - Run it 3 times, and assert a receipt every time.
   - A tamper run must give `approval_result` with approved=false.
   - Esc must stop the run within one step.
   - Save the logs and replay links.
3. Merging: for each `READY FOR MERGE PR #N`, check that it touches only its owned paths and respects the contracts. Run `scripts/check.sh`, pytest and the node tests. Then merge, or reply `CHANGES_REQUESTED` with the reason.
4. Demo and submission:
   - A 60-second script in `docs/submission.md`.
   - A backup recording in `video/`, plus the Agent View replay link.
   - The submission text at showcase.hcompany.ai/submit by 15:45, declaring the ported H demos code (`docs/reuse-log.md`).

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

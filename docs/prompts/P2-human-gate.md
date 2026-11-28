# P2 prompt: human gate (ask_user, approval, fingerprint, tamper, submission). ONE person, ONE feature: paste this whole file into your agent.

You are the P2 builder for Verified Apply (owner @PhillysTheBest). Issues #15 (tools part) and #16. Branch `16-human-gate`.
**Owned paths (only these):** `server/gate.py`, `server/fingerprint.py`, `server/tests/test_gate.py`
**Interface you code against (P1 owns it):** `server/events.py` -> `emit(type, **fields)` and the `STATE` dict. If it is not on main yet, use those names and mock them in tests.

## Get the code from (copy and adapt; `D = reference/computer-use-agents-demos`)
| Their file -> function | Goes into | What it gives you |
|---|---|---|
| `D/examples/counterfeit_detection/local_tools.py` -> `build_record_tool()` with `@tool(name=...)` | `server/gate.py` `build_gate_tools()` | the template for `ask_user` and `request_approval`. **Key fact (module docstring):** these functions run in OUR process; the SDK polling loop runs them when the agent calls them and posts the return value back. So a tool can emit an event, then block on a `threading.Event` until the human answers. |
| same file, docstring-as-instructions style | `server/gate.py` | put the descriptions from `contracts/tools.json` into the tool docstrings |
| `D/examples/counterfeit_detection/main.py` -> `_run_watched()` docstring | note in code | already-answered tool calls are not re-dispatched. Still make the tools idempotent by call id (`contracts/tools.json`). |
| `reference/job-application/frontend/src/pages/ApplicationDetails.tsx` | idea only (licence) | shape of the review-before-submit data |

## Build
1. `server/gate.py`: `router = APIRouter()` with `POST /api/answer`, `POST /api/approve`, `POST`+`GET /api/tamper`, `POST /api/page-state`, `GET /api/submit-allowed`, `POST`+`GET /api/submission`, exactly as in `contracts/api.md`.
2. `build_gate_tools()` returns `[ask_user, request_approval]`:
   - `ask_user`: `emit("question", call_id=..., field=..., question=...)`, set state `asking`, then wait up to 120 s for `/api/answer`. Return `{"answer": ...}`. A timeout returns `""` (leave the field blank).
   - `request_approval`: snapshot the fingerprint of the latest review page-state, `emit("approval", call_id, summary, fields, fingerprint)`, then wait for `/api/approve`. On Enter, recompute the fingerprint. If it differs, return `{"approved": false, "reason": "page changed"}`. Always `emit("approval_result", ...)`.
3. `server/fingerprint.py`: `sha256(url + "\n" + sorted "name=value" lines joined by "\n")`, hex, prefixed `sha256:`. `url` is the path only.
4. An approval is single-use. Any later page-state change voids it and makes `submit-allowed` false. `/api/submission` keeps the latest snapshot in memory, with a reference of `VA-` plus 6 random chars.

## Acceptance
`pytest server/tests/test_gate.py`, using FastAPI TestClient:
- the fingerprint is stable under key order
- an approval is void after a tamper re-post
- `submit-allowed` is true only after a matching approval, and false after the next change
- `ask_user` unblocks on `/api/answer` (run the tool in a thread)
- `GET /api/submission` returns 404, then the snapshot

Plus one live run where the agent asks one question and waits.
**Deadline:** `ask_user` ready for merge by 14:00; approval and fingerprint by 14:45.
**Stop:** if a local tool cannot block without the session timing out, post `@TYK3`. The fallback is steering with `send_message`, and the lead decides.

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

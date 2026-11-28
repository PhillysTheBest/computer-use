# P1 prompt: filler run + live narration (server core). ONE person, ONE feature: paste this whole file into your agent.

You are the P1 builder for Verified Apply (London Computer Use Hackathon, today). Issues #10, #12, #15 (keys part). Branch `12-filler-run`.
PR #6 (branch `agent/t2-hello-run`) already has `server/hai_client.py` and `server/hello.py`. Build on it:
`git fetch && git checkout -b 12-filler-run origin/agent/t2-hello-run && git rebase origin/main`

**Owned paths (only these):** `server/main.py`, `server/hai_client.py`, `server/hello.py`, `server/filler.py`, `server/events.py`, `server/skills/**`, `server/requirements.txt`, `server/tests/test_filler.py`, `.env.example`

## Get the code from (copy and adapt; `D = reference/computer-use-agents-demos`)
| Their file -> function | Goes into | What it gives you |
|---|---|---|
| `D/examples/_shared.py` -> `browser_env()`, `require_api_key()` | `server/hai_client.py` | browser environment for a start URL, key check |
| `D/examples/_shared.py` -> `run_session_streaming()` | `server/filler.py` | `create_session` + `wait_for_session` in a daemon thread so the API stays responsive |
| `D/examples/_shared.py` -> `_event_tailer()`, `_summarize_event()`, `_extract_body()` | `server/filler.py` | long-poll `client.sessions.get_session_changes(wait_for_seconds=...)`; turn each event into `events.emit("narration", text=<=12 words, step=n)` and `events.emit("field", record)` |
| `D/examples/counterfeit_detection/main.py` -> `_run_watched()` | `server/filler.py` | `client.start_session(tools=..., **params)`, `handle.wait_for_completion()` with retry on `httpx.TransportError`; live/replay URL `https://platform.hcompany.ai/agent-view/{handle.id}` -> `emit("live_view", url=...)` |
| `D/examples/counterfeit_detection/main.py` -> `tooled()` | `server/filler.py` | `Agent(name, description, instructions, environments=[browser_env(url)], answer_format=...)` with `tools=`, `max_steps`, `max_time_s` |
| `D/examples/qa/shared.py` -> `load_agent_skills()`, `_parse_skill_file()` | `server/filler.py` | loads `server/skills/narrate-and-gate.md` into `Agent(skills=...)` |
| `D/examples/extract_anything/server.py` | `server/main.py` | how they put a session behind a small HTTP server |
| `D/skills/hai-agents/SKILL.md`, `references/extras/agent-view-replay.md` | read | steering (pause, resume, cancel, send_message) and replay-link rules |

## Build
1. `server/events.py`: `emit(type, **fields)` adds `ts` (ISO) and fans out to every `GET /api/stream` SSE subscriber. Also `STATE = {"state": "idle", "session_id": None, "live_view": None, "page_state": None, "fields": {}}`, where `STATE["fields"][<form field name>] = field-record dict` is set on every `field` event (last write wins). P3's verifier (PR #28) reads this exact shape.
2. `server/main.py`: FastAPI on :8000. Serve `web/` at `/` and `testform/` at `/form/`. Routes: `POST /api/run` (409 if a run is active), `/api/pause`, `/api/resume`, `/api/cancel`, `/api/message`, `GET /api/stream`. Add `app.include_router(gate.router)` and `app.include_router(verifier.router)`. `server/gate.py` and `server/verifier.py` belong to @PhillysTheBest. Only if they are not on main yet, create minimal stubs (`router = APIRouter()`, `build_gate_tools() -> []`, `start_verifier(url) -> None`) and say so in the PR.
3. `server/filler.py`: start on `h/web-surfer-pro` (flash as fallback) with a browser at `$PUBLIC_BASE_URL/form/index.html`. The task is to fill from `contracts/facts.json` and never type anything in `not_claimed`. Pass `tools=gate.build_gate_tools()`. Emit `status`/`narration`/`field`/`live_view`/`error` per `contracts/api.md`. After `approval_result` with approved=true and the session ends, call `verifier.start_verifier(job_url)`.
4. `server/skills/narrate-and-gate.md`, with frontmatter `name` and `description`:
   - Before every action, write one line of at most 12 words naming the fact id.
   - If a field is not in the CV, call `ask_user`.
   - On the review page, call `request_approval`, and press Submit only if it returns approved.
   - Never log in, pay or submit anywhere else.

## Acceptance
- `curl -XPOST localhost:8000/api/run` puts `live_view` and narration on `/api/stream` within 30 s.
- Pause and resume work, and cancel stops within one step.
- A second run returns 409.
- `pytest server/tests/test_filler.py` passes (event-to-narration mapping on recorded fake events).
- One live run, with the replay link in the PR.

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

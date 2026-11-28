# Task board: Verified Apply in 5 parts (one feature per agent)

States: BACKLOG -> READY -> IN_PROGRESS -> REVIEW -> CI -> MERGED -> VERIFIED (plus BLOCKED, CHANGES_REQUESTED). Only the lead resolves cross-agent blockers or reassigns ownership.

**Roles today:** @PhillysTheBest (with his agents) owns P2 and P3. TYK3's Grok bot orchestrates the builders for P1 and P4 and may add builders (it edits only this table to do so; see `docs/grok-orchestrator-brief.md`). TYK3's Claude Code is the QA/merge seat: it owns P5, runs the checks and merges every PR. Builders post `READY FOR MERGE PR #N` on the board and do not merge their own PRs today.

Contracts are fixed first: `contracts/api.md` (v1 + `/api/submission`, b024fed), `contracts/tools.json`, `contracts/form-fields.json`, `contracts/facts.json`, `contracts/schemas/*`. Only the lead changes them.

| ID | Feature | Owner | State | Depends on | Owned paths | Issues |
|---|---|---|---|---|---|---|
| P1 | Filler run and live narration (server core) | BUILDER-1 (Claude) | IN_PROGRESS (PR #6 hello run) | contracts | `server/main.py`, `server/hai_client.py`, `server/hello.py`, `server/filler.py`, `server/events.py`, `server/skills/**`, `server/requirements.txt` | #10, #12, #15 (keys part) |
| P2 | Human gate: ask_user, approval, fingerprint, tamper, submission | @PhillysTheBest | READY | P1 `events.py` interface (below) | `server/gate.py`, `server/fingerprint.py`, `server/tests/test_gate.py` | #15 (tools part), #16 |
| P3 | Read-only verifier and receipt | @PhillysTheBest | READY | P2 `/api/submission` | `server/verifier.py`, `server/tests/test_verifier.py`, `web/receipt.mjs`, `web/receipt.css` | #17, #18 |
| P4 | Screen and test form UX | BUILDER-2 (Codex) | IN_PROGRESS (T3/T5/T6 merged in #24) | contracts; mock server until P1 lands | `web/**` except receipt files, `testform/**`, `data/**` | #14, #16 (UI part) |
| P5 | Tunnel, integration QA, demo, submission | MAIN (lead) | READY | P1-P4 | `scripts/**`, `tests/integration/**`, `video/**`, `docs/submission.md` | #19, #20, #21 |

Vertical slice first (13:00 gate): P1 hello run plus P4 test form opening through the tunnel. Then P1 fills and narrates, P2 adds the question and approval (14:00), P3 adds the receipt (14:45 freeze). P5 runs from 14:45.

## Shared server interface (P1 owns it, P2 and P3 code against it)
Python 3.11, FastAPI + uvicorn, `hai-agents` SDK. One process on :8000 (`contracts/api.md`).

```python
# server/events.py  (P1)
def emit(type: str, **fields) -> None        # adds ts, fans out to every /api/stream subscriber
STATE: dict                                   # {"state": "idle", "session_id": None, "page_state": None}

# server/gate.py  (P2)
router: fastapi.APIRouter                      # /api/answer, /api/approve, /api/tamper, /api/page-state,
                                               # /api/submit-allowed, /api/submission (GET and POST)
def build_gate_tools() -> list[hai_agents.Tool]  # ask_user, request_approval per contracts/tools.json

# server/verifier.py  (P3)
router: fastapi.APIRouter                      # GET /api/receipt
def start_verifier(job_url: str) -> None       # called by P1 after approval_result approved=true
```
`server/main.py` (P1) does `app.include_router(gate.router)`, `app.include_router(verifier.router)` and passes `gate.build_gate_tools()` into `start_session(tools=...)`. Until P2 and P3 land, P1 ships stub modules with these names. P2 and P3 replace the stubs in their own files.

## Reference code (cloned into `reference/`, gitignored; licences in `docs/reuse-log.md`)
- **hcompai/computer-use-agents-demos, MIT.** Port the code and keep the MIT header. Edit copies in our paths, never in `reference/`.
- **ttokttokttok/job-application (JobAgent): MIT with a non-commercial restriction.** Idea only, no code.
- **Aaru1801/donna: no licence.** Idea only, no code.
- **Nori: no public repo.** Idea only ("not claimed" provenance).

---

## P1: Filler run and live narration
- Owner: BUILDER-1 (Claude). Branch `12-filler-run`. Priority P0. Do not edit: `contracts/`, P2/P3 files, `web/`, `testform/`.

**Goal.** `POST /api/run` starts one H session on `h/web-surfer-pro` (or flash) with environment `h/browser` at `$PUBLIC_BASE_URL/form/index.html`. The task is to fill the form from `contracts/facts.json`. The session's events stream to the web over `GET /api/stream` as `status`, `narration`, `field`, `live_view` and `error`. Pause, resume and cancel map to H steering.

**Port from H demos (MIT):**
| Their file | What to take | Into |
|---|---|---|
| `examples/_shared.py` `browser_env()`, `require_api_key()` | environment builder, key check | `server/hai_client.py` |
| `examples/_shared.py` `run_session_streaming()` | `create_session` + `wait_for_session` in a daemon thread so the API stays responsive | `server/filler.py` |
| `examples/_shared.py` `_event_tailer()` / `_summarize_event()` | long-poll `get_session_changes(wait_for_seconds=...)`, shape-agnostic event summary; turn each into `emit("narration", text<=12 words, step=n)` and `emit("field", record)` | `server/filler.py` |
| `examples/counterfeit_detection/main.py` `_run_watched()` | `client.start_session(tools=...)`, agent-view URL `https://platform.hcompany.ai/agent-view/{id}` (emit as `live_view`, keep as replay link), retry on `httpx.TransportError` | `server/filler.py` |
| `examples/qa/shared.py` `load_agent_skills()` / `_parse_skill_file()` | Markdown skill with frontmatter, loaded into `Agent(skills=...)` | `server/skills/narrate-and-gate.md`, loader in `server/filler.py` |
| `skills/hai-agents/SKILL.md`, `references/extras/agent-view-replay.md` | correct SDK calls, replay link rules | read before coding |

**Skill text (narrate-and-gate):** before every action, first write one line of at most 12 words saying what you will do and which fact id you are using. Never type a value listed in `not_claimed`. If a field has no fact, call `ask_user`. On the review page, call `request_approval` and do not press Submit unless it returns `approved: true`. Never pay, log in or submit anywhere else.

**Acceptance.** `curl -XPOST :8000/api/run` produces a `live_view` event, then narration lines, within 30 s on `/api/stream`. `/api/pause` and `/api/resume` work, and Esc (`/api/cancel`) stops the session within one step. A second `/api/run` returns 409. `.env.example` lists `HAI_API_KEY` (or whatever the SDK reads) and `PUBLIC_BASE_URL`.
**Tests.** A unit test for event-to-narration mapping with recorded fake events, plus one live run with its replay link pasted in the PR.
**Stop.** Stop if the same H call fails 3 times, or if steering pause does not exist in the SDK. Ask the lead before changing an event shape.

## P2: Human gate (ask_user, approval, fingerprint, tamper, submission)
- Owner: @PhillysTheBest. Branch `16-human-gate`. Priority P0. Do not edit: `server/main.py`, `server/filler.py`, `contracts/`.

**Goal.** Two local tools block the agent until the human answers. The approval is bound to a page fingerprint. The test form's Submit is gated, and the submitted snapshot is stored for the verifier.

**Port from H demos (MIT):**
| Their file | What to take | Into |
|---|---|---|
| `examples/counterfeit_detection/local_tools.py` `build_record_tool()` with `@tool(name=...)` | Local tool pattern. The function runs in OUR process and the SDK polling loop posts the return value back to the session. So `ask_user` can `emit("question", ...)` and then block on a `threading.Event` until `POST /api/answer` sets it, with a timeout of about 120 s that returns "no answer, leave blank". This is the answer to the brief's "can a custom tool hold a run open". It still needs one live test. | `server/gate.py` `build_gate_tools()` |
| same file, the docstring-as-instructions style | the tool docstring tells the agent exactly when to call it | `server/gate.py` |
| `examples/counterfeit_detection/main.py` docstring note "already-answered tool calls are not re-dispatched" | safe to resume polling after a blip | note in code |

**Ideas only (no code):** JobAgent `frontend/src/pages/ApplicationDetails.tsx`, which shows the review-before-submit screen. That goes to P4 for the UI. P2 only provides the data.

**Build fresh:** `server/fingerprint.py` implements `sha256(url + "\n" + sorted name=value lines)`, hex, prefixed `sha256:` (`contracts/api.md`). The approval is single-use and is voided by any later page-state change. The tamper flag is in-memory, and `submit-allowed` follows the rules in api.md. `/api/submission` stores the latest snapshot and assigns `VA-` plus 6 random chars.
**Acceptance.** pytest covers: fingerprint stable under key order; approval void after a tamper re-post; submit-allowed true only after a matching approval and false after the next change; ask_user unblocks on `/api/answer`; GET `/api/submission` returns 404 and then the snapshot. One live run where the agent asks one question and waits.
**Stop.** If a local tool cannot block (session times out), post on the board. The fallback is steering (`send_message` after the answer), decided by the lead.

## P3: Read-only verifier and receipt
- Owner: @PhillysTheBest. Branch `17-verifier-receipt`. Priority P0. Do not edit: other server files, `web/` except the two receipt files.

**Goal.** After approval, a second H session opens `$PUBLIC_BASE_URL/form/confirmation.html` (which renders from `GET /api/submission`). It reads every field in text mode and returns structured output. The server joins that with the field records into `contracts/schemas/receipt.schema.json` and emits a `receipt` event. The web shows a receipt table.

**Port from H demos (MIT):**
| Their file | What to take | Into |
|---|---|---|
| `examples/qa/shared.py` `build_reviewer_agent()` + `ReviewResult` | a read-only reviewer agent with `answer_format=Model.model_json_schema()`; make a `VerifierResult` model `{reference, fields:[{field,value}]}` | `server/verifier.py` |
| `examples/qa/prompts/reviewer_instructions.md` | how to phrase "observe only, do not click or type" | verifier instructions in `server/verifier.py` |
| `examples/extract_anything/functions/_common.py` `run_extraction()` / `parse_answer()` | run a session and parse `latest_answer` into a Pydantic model, with a time budget | `server/verifier.py` |
| `examples/extract_anything/functions/job_listings.py` | example of a typed extraction schema | shape reference |

**Ideas only:** Nori's provenance. Each receipt row shows its source (a fact id, `user` or `blank`), and anything in `not_claimed` is shown as "not claimed". `checked` is true only when the verifier read the same value.
**Acceptance.** `GET /api/receipt` validates against the receipt schema (AJV or jsonschema in a test). It includes `verifier_session` and `replay_url`. A mismatched value gives `checked:false`. `web/receipt.mjs` exports `renderReceipt(el, receipt)` with columns field, value, source, checked, plus a replay link. P4 imports it.
**Stop.** If 2 concurrent sessions hit 429, run the verifier only after the filler session ends and tell the lead.

## P4: Screen and test form UX
- Owner: BUILDER-2 (Codex). Branch `14-screen-ux`. Priority P0. Do not edit: `server/**`, `web/receipt.*`, `contracts/`.

**Goal.** Finish wiring `web/` to the real `/api/stream`: step log with time (captions), browser speech, a question prompt (posts `/api/answer`), an approval panel with the spoken summary ("41 fields: 34 from CV, 5 from you, 2 blank. Approve?"), Space/Esc/Enter, and a tamper switch. Test form: Submit posts `/api/submission` after `submit-allowed`, and `confirmation.html` renders only from `GET /api/submission` (b024fed).

**Ideas only (no licence for code):**
| Their file | Idea |
|---|---|
| Donna `src/audio.ts`, `src/donna/DotOrb.tsx` | a visible "speaking" orb that pulses while speech plays, so deaf and hard-of-hearing viewers can see when audio is active |
| Donna `src/donna/pages/candidate.tsx` | a page where the gate visibly holds (Submit shows "Blocked: not approved") |
| JobAgent `frontend/src/pages/ApplicationDetails.tsx`, `Dashboard.tsx` | a review-before-submit layout: field, value, source chip |

**Acceptance.** Against a mock SSE server (put it in `tests/fixtures/`, agreed with MAIN): a question appears and is spoken and answered by keyboard only; Enter approves and Esc cancels; the tamper switch makes the next approval fail visibly; the receipt renders via `renderReceipt`. `node --test web/app.test.cjs testform/form.test.cjs` and `scripts/check.sh` pass.
**Stop.** If you need a new event field or endpoint, ask the lead on the board.

## P5: Tunnel, integration QA, demo, submission
- Owner: MAIN (lead). Branch `19-qa-demo`. Priority P0.

**Goal.** `scripts/dev.sh` starts uvicorn and `cloudflared tunnel --url http://localhost:8000` and writes `PUBLIC_BASE_URL`. `tests/integration/` covers: three full runs in a row each ending in a receipt; the tamper switch cancels the approval every time; Esc stops within one step. Then a 60-second script, a backup recording plus the Agent View replay link, and the submission text.

**Port / reuse from H demos (MIT):**
| Their file | What to take |
|---|---|
| `examples/software_qa/.claude/skills/holo-qa/SKILL.md`, `skills/hai-qa-via-cli/SKILL.md` | drive a QA pass of our own test form with the `holo` CLI (a stress case: unlabelled button, mouse-only date picker) |
| `examples/software_qa/qa/*.md` | the format for written QA scenarios, used for `tests/integration/scenarios/*.md` |

**Acceptance.** Evidence (logs and replay links) for each gate in `docs/submission.md`; submitted before 15:45.

---

## Completion report (post on the board)
`STATUS: <task> <done|blocked|in progress>` / `EVIDENCE:` / `NOT TESTED:` / `NEXT:` / `NEED:`.

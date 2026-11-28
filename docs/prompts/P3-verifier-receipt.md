# P3 prompt: read-only verifier + receipt (server side). ONE person, ONE feature: paste this whole file into your agent.

You are the P3 builder for Verified Apply (owner @PhillysTheBest). Issue #17. Branch `17-verifier-receipt`.
The web receipt table is already merged (`web/receipt.mjs`, PR #25). Match the receipt shape it expects, and do not edit it.
**Owned paths (only these):** `server/verifier.py`, `server/tests/test_verifier.py`
**Interface:** `events.emit(type, **fields)` and `events.STATE` (from P1). The confirmation page renders from gate's `GET /api/submission` (from P2).

## Get the code from (copy and adapt; `D = reference/computer-use-agents-demos`)
| Their file -> function | Goes into | What it gives you |
|---|---|---|
| `D/examples/qa/shared.py` -> `build_reviewer_agent()` + `ReviewResult` | `server/verifier.py` | `build_verifier_agent(url)` + `VerifierResult(BaseModel)` with `reference: str` and `fields: list[{field, value}]`; `Agent(..., environments=[browser_env(url)], answer_format=VerifierResult.model_json_schema())` |
| `D/examples/qa/prompts/reviewer_instructions.md` | verifier instructions | wording for "observe only: do not click, type or submit; read every field on the page as text" |
| `D/examples/extract_anything/functions/_common.py` -> `run_extraction()`, `parse_answer()` | `server/verifier.py` | run the session with a time budget and parse `latest_answer` into `VerifierResult` |
| `D/examples/extract_anything/functions/job_listings.py` | shape reference | an example of a typed extraction schema |
| `D/examples/_shared.py` -> `browser_env()` (or P1's `server/hai_client.py` once merged) | `server/verifier.py` | the environment |
| Nori (no repo) | idea only | "not claimed" provenance |

## Build
1. `server/verifier.py`: `router = APIRouter()` with `GET /api/receipt` (the latest receipt, or 404).
2. `start_verifier(job_url)` runs in a thread: one NEW, read-only H session on `$PUBLIC_BASE_URL/form/confirmation.html`.
3. Join the verifier's values with the filler's field records into `contracts/schemas/receipt.schema.json`. Get the records from `emit("field", ...)` or `STATE`; agree with P1 on the board if unclear. The receipt has:
   - `job_url` and `submitted: false`
   - `counts{from_cv, from_user, blank}`
   - `fields[{field, value, source, checked}]`, where `checked` is true only if the verifier read the same value
   - `verifier_session`, `replay_url` (`https://platform.hcompany.ai/agent-view/<id>`) and `checked_at`
4. Then `emit("receipt", receipt=...)` and set state `done`.

## Acceptance
- pytest validates a built receipt against `contracts/schemas/receipt.schema.json` with `jsonschema`.
- A mismatched value gives `checked: false`.
- One live run, with its replay link in the PR.

**Session budget:** 3 concurrent sessions per account. On a 429, start the verifier only after the filler session ends.
**Deadline:** ready for merge by 14:45 (target; freeze is 15:20).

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

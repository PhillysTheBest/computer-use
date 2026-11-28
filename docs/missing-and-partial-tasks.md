# Missing and partial features: tasks to finish

Audit of `origin/main` at `6e6f526` (PR #78), 28 Nov, 15:18 London time. Verdicts come from reading the code, not the docs.
Deadline: submissions close at **16:00**. Each task has owned files and a test that marks it done. Smallest first.

| # | Feature | Verdict | Size |
|---|---|---|---|
| 1 | Keyboard controls (Space to resume) | Partial | XS |
| 2 | Cognee Cloud memory wired into the run | Partial | S |
| 3 | Local memory fallback (follows from 2) | Partial | XS |
| 4 | Evidence validation (hard block) | Partial | S |
| 5 | Agent heartbeat / stall detection | Missing | S |
| 6 | Backend performance telemetry | Missing | S |
| 7 | Frontend performance telemetry | Missing | S |
| 8 | Connection recovery interface | Partial | S |
| 9 | Persistent sessions + automatic reconnection | Partial | S |
| 10 | Failure recovery without repeating fields | Partial | M |
| 11 | Manual takeover and handback | Missing | M |
| 12 | Agent speed benchmark (Flash vs Pro) | Missing | M (needs credits) |
| 13 | Automated reliability testing | Partial | M |

---

## 1. Keyboard controls: Space toggles pause and resume
- **Now:** `web/app.mjs:615` only clicks `pause`. Esc and Enter already work.
- **Do:** if the run is paused, Space clicks the resume control. Otherwise it clicks pause.
- **Files:** `web/app.mjs`, `web/app.test.cjs`
- **Done when:** a test presses Space twice and gets pause, then resume.

## 2. Cognee Cloud memory in the run path
- **Now:** `server/memory.py` `find_evidence()` exists and has tests, but nothing in `filler.py` or `main.py` calls it.
- **Do:** in `filler.py` `build_task` / `build_task_real` (or in the `ask_user` path), call `memory.find_evidence(question, facts)` for each form field label. Offer only the returned facts. Emit the log (`status`, `ids`, `ms`) as an event so the UI and receipt can show "evidence from Cognee". Add `COGNEE_ENABLED`, `COGNEE_*` to `.env.example` if any are missing.
- **Files:** `server/filler.py`, `server/tests/test_filler.py`, `.env.example`
- **Done when:** a test with a mocked Cognee client shows the task or prompt contains only the matched facts, and an event carries `status: "hit"`.

## 3. Local memory fallback
- **Now:** the fallback already exists in `memory.py` (timeout, HTTP error or miss returns all local facts), but it only works once task 2 is done.
- **Do:** after task 2, add one filler-level test where Cognee raises a timeout and the run still builds a task with all local facts.
- **Files:** `server/tests/test_filler.py`
- **Done when:** that test passes.

## 4. Evidence validation: block unsupported claims
- **Now:** a "NOT CLAIMED" list sits in the prompt (`filler.py:158`), and the verifier records provenance (`verifier.py:44`). Nothing rejects an answer that has no source fact.
- **Do:** in `gate.py` `request_approval_impl` (or `filler.normalise_record`), mark any field whose value doesn't match a fact from `contracts/facts.json` or a user `ask_user` answer as `unsupported`. Show it in red on the approval panel, and refuse approval while unsupported fields remain (or require an explicit override).
- **Files:** `server/gate.py`, `server/tests/test_gate.py`, `web/app.mjs`
- **Done when:** a test where a field value says "PhD" with no matching fact gets `approved: false` with an unsupported reason.

## 5. Agent heartbeat / stall detection
- **Now:** only the SSE `: keepalive` comment (`server/events.py:91`).
- **Do:** in `filler.py` `_tail`, track the time of the last change from H. If there is nothing for more than N seconds (say 45), emit `status` with `stalled: true` and a narration line ("The agent has gone quiet, checking…"), and clear it on the next change. Emit a `heartbeat` event every 10 s while a run is active, with `{last_change_s, session_status}`. In the web app, show "stalled" on the status pill.
- **Files:** `server/filler.py`, `server/tests/test_filler.py`, `web/app.mjs`
- **Done when:** a test with a fake client that returns no changes for longer than the threshold gets a stalled event.

## 6. Backend performance telemetry
- **Do:** add a small `server/telemetry.py` that records `run_started`, `first_field_ms`, `fill_ms`, `approval_wait_ms`, `verify_ms`, `retries`, `reconnects`, `memory_hit_rate`, and `verifier_match_rate` (matched fields over all fields). Expose it at `GET /api/metrics` and put it in the receipt under `metrics`. If the receipt schema doesn't allow extra keys, update `contracts/schemas/receipt.schema.json` and post the change on the board.
- **Files:** `server/telemetry.py` (new), `server/filler.py`, `server/verifier.py`, `server/main.py`, `server/tests/test_telemetry.py` (new), and `contracts/schemas/receipt.schema.json` if needed
- **Done when:** `/api/metrics` returns numbers after a mocked run, and a test asserts the keys.

## 7. Frontend performance telemetry
- **Do:** in `web/app.mjs` and `web/narration.mjs`, use `performance.now()` to measure narration delay (time from the event arriving to speech starting), keydown-to-action latency (Space, Esc, Enter) and time from an SSE event to the DOM update. Keep the last 50 readings, show the medians in a small "Performance" details panel, and add them to the downloaded receipt.
- **Files:** `web/app.mjs`, `web/narration.mjs`, `web/index.html`, `web/app.test.cjs`
- **Done when:** a test fires a keydown and gets a latency reading of 0 or more.

## 8. Connection recovery interface
- **Now:** `EventSource` reconnects by itself, history replays with dedupe (`web/replay.mjs`), and `stream.onerror` is at `app.mjs:338`. There is no visible state.
- **Do:** on `onerror`, show a banner ("Connection lost, reconnecting…") with `role="status"`. On `onopen` after an error, show "Reconnected, progress restored" for 3 s, then rebuild the fields and captions from the replayed history (or from `GET /api/state`).
- **Files:** `web/app.mjs`, `web/index.html`, `web/style.css`, `web/app.test.cjs`
- **Done when:** a test simulates error then open, and the banner appears and then clears with the field list intact.

## 9. Persistent sessions + automatic reconnection
- **Now:** `_tail` swallows exceptions and loops, and `wait_for_completion` retries once on `httpx.TransportError`.
- **Do:** make the reconnect explicit. Use exponential backoff (1, 2, 4, 8 s, with a cap), count reconnects in telemetry (task 6), emit a `reconnecting` / `reconnected` narration, and keep the same H session id and cursor (`from_index`) so browser state is kept. Document that the H session (not ours) holds the browser state.
- **Files:** `server/filler.py`, `server/tests/test_filler.py`
- **Done when:** a test where the fake client raises a `TransportError` twice and then succeeds shows the tail resuming from the same `from_index` with 2 reconnects counted.

## 10. Failure recovery without repeating completed fields
- **Do:** persist the filled field records (from `field` events) in `events.STATE`. If a run fails or stalls, `POST /api/run` with `resume: true` starts a new H session whose task lists "ALREADY FILLED, verify but do not retype:" plus those fields, so only the remaining fields get filled. Use the `gate.py` idempotency keys so a repeated `ask_user` reuses its earlier answer.
- **Files:** `server/filler.py`, `server/main.py`, `server/tests/test_filler.py`, `contracts/api.md` (new optional `resume` flag, post it on the board)
- **Done when:** a test where a resumed task contains only the unfilled fields passes, and a repeated `ask_user` returns the cached answer without a new prompt.

## 11. Manual takeover and handback
- **Do:** add a "Take over" button to the web app. It pauses the H session (`pause()`), opens the live browser view (the share URL already used for replay) so the user can act, and shows a "Hand back" button. Hand back calls `resume()` plus `send_message("The user changed the page by hand. Re-read the page before continuing.")`, and then re-posts the page state so the fingerprint is recomputed. The gate already invalidates approval if values change.
- **Files:** `server/main.py` (`/api/takeover`, `/api/handback`), `server/filler.py`, `web/index.html`, `web/app.mjs`, tests in `server/tests/test_main.py` and `web/app.test.cjs`
- **Done when:** a test where takeover gives a paused state and handback gives a resumed state with the message sent passes, and a value changed during takeover voids an existing approval.

## 12. Agent speed benchmark: Flash vs Pro
- **Now:** only `FILLER_MODEL` switching (`filler.py:35`).
- **Do:** add `scripts/benchmark.py`. It runs the test form N times (3 is enough) with `holo4-35b-a3b` (Flash) and `holo4-27b` (Pro), records the time to the review page, the number of steps, the success rate and the number of fields correct (from the verifier), and writes `docs/benchmark.md` with a table. **This uses real H credits and parallel sessions (limit 3), so run it on a machine with `HAI_API_KEY`.** Report only numbers that were actually measured.
- **Files:** `scripts/benchmark.py` (new), `docs/benchmark.md` (generated)
- **Done when:** the script runs end to end and the table holds real measured numbers.

## 13. Automated reliability testing
- **Now:** one integration test (`tests/integration/test_run_three.py`, cancel), and tamper covered at unit level.
- **Do:** add integration tests with a mocked H client for success (fill, approve, submit, receipt validated against the schema), cancel, tamper (value changed after approval leads to submission refused) and recovery (transport error mid-run, then resume, then completed with no duplicate fields). Make sure `scripts/check.sh` runs `pytest tests/integration` so CI covers them.
- **Files:** `tests/integration/test_reliability.py` (new), `scripts/check.sh`
- **Done when:** `scripts/check.sh` runs and all 4 scenarios pass. Report the actual output.

---

## Suggested order for the remaining time
1, 2, 3, then 8, 5, 9, then 6, 7, then 4, then 13, then 10, 11, 12.
If time runs out, items 10 to 12 are the ones to drop from the pitch claims. Don't claim them in the demo unless they are merged and tested.

## Rules (from AGENTS.md)
Use a branch named `<issue#>-<slug>` from a fresh `main`, stage only your own files, and run `scripts/check.sh` before the PR. Post any contract change (`contracts/api.md`, receipt schema) on the board.

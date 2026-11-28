# Architecture

Verified Apply runs as one Python process on `:8000` (FastAPI + uvicorn) and two H Agents API sessions. The shapes are binding in `contracts/` (`api.md`, `tools.json`, `form-fields.json`, `facts.json`, `schemas/*`). This page summarises them. It does not replace them.

## Components

| Component | File(s) | Owner | Job |
|---|---|---|---|
| Server shell | `server/main.py`, `server/events.py` | P1 | Serves `web/` at `/`, `testform/` at `/form/` and the JSON API at `/api/*`. `events.emit()` fans every event out to `GET /api/stream` (SSE). `events.STATE` holds the run state. |
| Filler | `server/filler.py`, `server/skills/narrate-and-gate.md`, `server/hai_client.py` | P1 | Starts one H session (`h/web-surfer-pro` model, `h/browser` environment) on `$PUBLIC_BASE_URL/form/index.html` with the facts from `contracts/facts.json`. Turns H step events into `narration`, `field`, `screen` and `live_view` events. Maps Space, Esc and messages to H pause, resume, cancel and `send_message`. |
| Human gate | `server/gate.py`, `server/fingerprint.py` | P2 | The two local tools `ask_user` and `request_approval`. They run in our process and block the H session until the human answers. Also: page-state fingerprint, single-use approval, tamper switch, `submit-allowed` and the stored submission. |
| Verifier | `server/verifier.py` | P3 | After an approved submit, starts a second read-only H session (text mode) on `/form/confirmation.html`. It reads every field back as structured output, and the server joins that with the filler's field records into the receipt. |
| Voice | `server/tts.py` | PR #35 | `/api/tts` proxies ElevenLabs when `ELEVENLABS_API_KEY` is set. Without it, the browser's own speech is used. |
| Screen | `web/` (`app.mjs`, `narration.mjs`, `receipt.mjs`) | P4 (`receipt.*` P3) | Step log with captions, speech, question prompt, approval panel, keyboard control (Space, Esc, Enter), live agent screen and receipt table. |
| Test form | `testform/` | P4 | A 3-page form (form, review, confirmation) with traps: an unlabelled continue button, a pointer-only date picker, a field the CV cannot answer, and the tamper switch. Posts page-state on every load and change. |

## Data flow (one run)

```
web  --POST /api/run-->  filler --start_session(tools=[ask_user, request_approval])--> H session 1 (cloud browser)
                                                                                         |
   H browser opens $PUBLIC_BASE_URL/form/index.html (through the cloudflared tunnel)  <--+
   testform --POST /api/page-state {url, fields}--> gate (fingerprint = sha256(path + sorted name=value))
   H events --> filler --emit--> narration / field / screen --SSE /api/stream--> web (speech + log)

   field not in the CV:  agent calls ask_user --> gate emits question, state=asking, blocks <=120 s
                         web POST /api/answer --> gate returns {"answer"} --> agent types it
   review page:          agent calls request_approval --> gate emits approval {summary, fields, fingerprint}, blocks <=300 s
                         web POST /api/approve --> gate re-checks the current fingerprint --> {"approved": bool, "reason"}
   submit:               testform GET /api/submit-allowed --> POST /api/submission (403 unless the fields match the approved page)
                         gate stores the snapshot with reference VA-XXXXXX

   filler sees approved + session done --> verifier.start_verifier() --> H session 2 (read-only, text mode)
   confirmation.html renders from GET /api/submission --> verifier reads it --> receipt event + GET /api/receipt
```

## Trust boundaries and why each one is there

- **Approval is bound to the screen.** The fingerprint covers the page path and every field value. Any later page-state change voids the approval, and the grant can be used once. `/api/submission` also refuses fields that differ from the approved page. The tamper switch on the review page demonstrates this live.
- **The approval panel shows the page, not the agent.** The values shown come from the review page's own page-state, not from the agent's account of them (PR #40, pending merge).
- **Real forms are never submitted.** On a job-URL run (T14 stretch) no page-state arrives and `STATE["job_url"]` is not the test form, so `request_approval` always answers not approved and tells the agent to stop (PR #41, pending merge).
- **Facts only.** The skill forbids typing anything in `not_claimed`. Every field record has a `source`: a fact id, `user` or `blank`. The receipt shows the CV line, or "not claimed" (PR #43, pending merge).
- **A separate verifier.** The receipt's `checked` is true only if a second, read-only session read the same value. `submitted` is true only if the confirmation page shows the reference the gate stored.
- **Cancel.** Esc sets `STATE["cancelled"]`, which releases any blocked gate tool at once, and cancels the H session. The verifier's session is interrupted too (PR #39, pending merge).

## External dependencies and fallbacks

| Dependency | Used for | Fallback |
|---|---|---|
| H Agents API (`agp.eu.hcompany.ai`, `HAI_API_KEY`) | filler and verifier sessions, Agent View replay links | recorded backup run plus its public replay link |
| cloudflared quick tunnel (`PUBLIC_BASE_URL`) | the H cloud browser must reach our test form | restart the tunnel and update `.env` |
| ElevenLabs (`ELEVENLABS_API_KEY`, optional) | narration voice | browser `speechSynthesis` |

Limits: 3 concurrent H sessions per account. A run uses at most 2 (filler, then verifier). The filler gives H `max_time_s=900`. The tools run inside the SDK's wait loop, so one human pause must fit inside that time.

## Known limitations (14:30)

- Esc very early in a run (before the cloud browser has booted) can leave the H session running. Found by #19 QA (session d7ce4b83). This is a P1 fix and is still open.
- State lives in memory and holds one run at a time. A server restart loses the latest submission and receipt.
- The job-URL stretch fills a real form but stops before submit and skips the receipt.

Cross-cutting decisions are recorded in `docs/decisions/` and on the board (issue #7).

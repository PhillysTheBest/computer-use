# Architecture

One Python process (`server/`, FastAPI on :8000) serves the dashboard (`web/`), the test form (`testform/` at `/form/*`) and the JSON/SSE API (`contracts/api.md`). The H cloud browser cannot reach localhost, so a cloudflared quick tunnel exposes :8000 and the server reads it from `PUBLIC_BASE_URL`.

```
 user (keyboard, speech)                     H Agents API (cloud)
        |                                  +--------------------------+
   web/ dashboard  <-- SSE /api/stream --  |  filler session          |
        |  POST /api/run|pause|cancel|     |  h/web-surfer-pro        |
        |  answer|approve|tamper           |  h/browser -> /form/*    |
        v                                  |  tools: ask_user,        |
   server/ (one process)                   |         request_approval |
     main.py    routes, run control        +-----------+--------------+
     filler.py  starts the filler, tails   |           | page-state, submission
                events -> narration/field  |           v
     gate.py    tools block until human;   |    testform/ (via tunnel)
                fingerprint, submit gate   |           ^
     verifier.py second read-only session  +-- verifier session (text mode)
                -> receipt                     reads /form/confirmation.html
     events.py  STATE + SSE fan-out
     tts.py     ElevenLabs proxy (optional)
```

## Components and owners
| Component | File(s) | Owner |
|---|---|---|
| Run control, SSE, filler, narration | `server/main.py`, `filler.py`, `events.py`, `hai_client.py`, `skills/` | P1 |
| Human gate: ask_user, approval, fingerprint, tamper, submission | `server/gate.py`, `fingerprint.py` | P2 |
| Read-only verifier and receipt | `server/verifier.py`, `web/receipt.mjs` | P3 |
| Dashboard and test form | `web/**`, `testform/**` | P4 |
| Tunnel, QA, demo, submission | `scripts/**`, `tests/integration/**`, `video/**` | P5 (lead) |

## Data flow of one run
1. `POST /api/run` resets STATE and the gate, then starts the filler session at `$PUBLIC_BASE_URL/form/index.html` with the facts from `contracts/facts.json` and the narrate-and-gate skill.
2. The filler tails `get_session_changes` and emits `narration` (at most 12 words), `field` (one record per form field, stored in `STATE["fields"]`), `screen` and `live_view`.
3. `ask_user` and `request_approval` run in our process inside the SDK's tool loop. They emit `question` / `approval` and block on a `threading.Event` until `POST /api/answer` / `/api/approve` (or timeout, cancel, reset).
4. The test form posts `page-state` on load and on every change. Approval snapshots the review page's fingerprint; Enter re-checks it. Submit calls `GET /api/submit-allowed`, then `POST /api/submission` (stored in memory, reference `VA-XXXXXX`).
5. After the filler ends with an approval, `verifier.start_verifier` opens a second session on `/form/confirmation.html` (rendered from `GET /api/submission`), reads every value as text, and joins it with `STATE["fields"]` into the receipt (`contracts/schemas/receipt.schema.json`). `receipt` event, then `done`.

## External dependencies and fallbacks
| Dependency | Fallback |
|---|---|
| H Agents API, 3 concurrent sessions per account | One filler + one verifier per run; each runner cancels its session when done (pro settles as idle and would hold a slot). Verifier retries once on a transient failure. |
| Custom tools holding a run open | Confirmed live. Fallback was steering (`send_message`). |
| Page fingerprint | Fallback: ask again after any page change (used on third-party forms, which post no page-state). |
| ElevenLabs TTS | Browser speech synthesis. |
| cloudflared quick tunnel | Restart the tunnel and set the new `PUBLIC_BASE_URL`; the fingerprint uses the path only, so the host does not matter. |
| Live demo | Recorded backup run plus the public replay link. |

## Decisions
Cross-cutting decisions live in `docs/decisions/`. Contracts (`contracts/`) are changed only by the lead.

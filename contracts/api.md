# Server API and events (contract v1)

One process, `server/`, on **http://localhost:8000**. It serves:
- `/` and `/web/*` from `web/` (static, no build step)
- `/form/*` from `testform/` (static)
- `/api/*`, the JSON API below

The H cloud browser cannot reach localhost, so port 8000 is exposed with
`cloudflared tunnel --url http://localhost:8000`. The server reads the public base from
`PUBLIC_BASE_URL` in `.env`; the filler's start URL is `$PUBLIC_BASE_URL/form/index.html`.
All testform fetches use **relative** URLs (`/api/...`) so they work through the tunnel.

## Web -> server
| Call | Body | Effect |
|---|---|---|
| `POST /api/run` | `{}` | start the filler session (409 if one is running) |
| `POST /api/pause`, `POST /api/resume` | `{}` | Space key toggles |
| `POST /api/cancel` | `{}` | Esc key, cancels the H session |
| `POST /api/message` | `{"text": "..."}` | user takeover note or steering |
| `POST /api/answer` | `{"call_id": "...", "answer": "..."}` | answers ask_user |
| `POST /api/approve` | `{"call_id": "...", "approved": true}` | Enter = true, Esc on the approval panel = false |
| `POST /api/tamper` | `{"on": true}` | demo switch; the testform reads it |
| `GET /api/receipt` | | latest receipt JSON, or 404 |

## Testform -> server
| Call | Body / response | Rule |
|---|---|---|
| `POST /api/page-state` | `{"url": location.pathname, "fields": {name: value}}` | send on load and on every change, on every page |
| `GET /api/tamper` | `{"on": bool}` | review page polls every 1 s; when on, it changes `job_title` to `<value> (changed)` and re-posts page-state |
| `GET /api/submit-allowed` | `{"allowed": bool, "reason": str}` | Submit checks this; if not allowed, show "Blocked: not approved" and stay. If the fetch fails (page opened standalone), allow. |

The confirmation page shows a reference `VA-` plus 6 characters and every field as plain text, because the verifier reads it in text mode.

## Fingerprint
`sha256(url + "\n" + sorted "name=value" lines joined by "\n")`, hex, prefixed `sha256:`.
`url` is the path only (`/form/review.html`), so the tunnel host does not matter.
Computed on the server only. When `request_approval` arrives, the server snapshots the fingerprint of
the latest review page-state (what the user hears). When the user presses Enter, it recomputes from
the latest page-state; if it differs, the tool returns `{"approved": false, "reason": "page changed"}`
and the server emits `approval_result`. An approval is single-use and makes `submit-allowed` true until the next page change.

## Server -> web: Server-Sent Events at `GET /api/stream`
Each SSE `data:` line is one JSON object `{"type": ..., "ts": ISO, ...}`:

| type | fields |
|---|---|
| `status` | `state`: `idle, starting, running, paused, asking, approving, submitting, verifying, done, cancelled, failed`; `session_id` |
| `narration` | `text` (at most 12 words, speak it), `step` (int) |
| `field` | one field record (`schemas/field-record.schema.json`) |
| `question` | `call_id`, `field`, `question` |
| `approval` | `call_id`, `summary`, `fields[]`, `fingerprint` |
| `approval_result` | `approved`, `reason` |
| `live_view` | `url` |
| `receipt` | `receipt` (`schemas/receipt.schema.json`) |
| `error` | `message` |

Narration: the web speaks `narration` events, questions and approval summaries; it keeps at most
2 lines queued, drops stale ones, and logs each line with its time (captions).

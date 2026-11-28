# H Agents API notes (T0)

Read 28 Nov 12:40-12:55 from hub.hcompany.ai (index: /llms.txt; pages under /agents-api/...). "Docs say" means read, not run. Nothing here is tested yet unless marked TESTED.

## The eight questions

1. **Key variable and base URL.** The SDKs and CLI read `HAI_API_KEY` (the quickstart's `H_API_KEY` is outdated). EU base `https://agp.eu.hcompany.ai/api/v2`, US `https://agp.hcompany.ai/api/v2`. Bearer auth. Python `pip install hai-agents`, `from hai_agents import Client`; `Client()` reads the env var. Cheap key test: `GET /sessions/quota`.

2. **Can a custom tool hold a run until the user answers?** Docs say yes. When the agent calls a declared tool, the session sits in `awaiting_tool_results` until we POST `/sessions/{id}/tool_results` for every pending call. Calls still unresolved when the turn ends (for example at `max_time_s`) fail with a model-visible error, so **do not set a tight `max_time_s`**. With the Python SDK, tools passed as `tools=[fn]` run inside our process while `session.stream(tools=...)` or `wait_for_completion()` is running, so a tool function can block on a queue until the user answers in the web UI. NOT TESTED: whether there is a hidden server-side wait cap. Steering fallback: no tool; the agent stops and answers with a question, the session is created with `idle_timeout_s` and we reply with `POST /messages` (that also auto-resumes a paused session).
   Also available: **tool approvals**. A held call shows in `pending_approvals` and is decided with `POST /tool_approvals {call_id, action: approve|deny, message}`. Docs do not say how to mark our own custom tool as needing approval, so we do not rely on it.

3. **Events per step.** `GET /sessions/{id}/changes?from_index=N&wait_for_seconds=25` (204 = nothing new). Envelope `{type, data, timestamp}`. Steps are `type: AgentEvent` with `data.kind`:
   - `policy_event`: `content` (the agent's message, may be null), `reasoning_content`, `tool_reqs[{tool_name, args, id}]`. **This is the narration source**: use `content`, or build a line from `tool_reqs` (e.g. `type` + field) when content is null.
   - `observation_event`: screenshot `image`, `metadata.url`, `metadata.title`, `metadata.text` (page markdown only if mode `markdown: true`).
   - `tool_result`, `answer_event`, `error_event`, `message_event`, `flow_event` (pause/resume).
   Other types: `ActiveStateChangeEvent` (`data.state == "awaiting_tool_results"` + `pending_tool_calls`), `AgentRunStatusChangeEvent` (paused/resumed), `LiveViewUrlEvent` (`live_view_url`), `AgentCompletionEvent`, `AgentErrorEvent`. So there is no dedicated "intent" event; the plain text comes from `policy_event.content`. The skill must tell the agent to put one short intent line in its message every step. NOT TESTED: how often `content` is null in practice.

4. **Pause, resume, send_message, cancel mid-step.** `POST /pause`, `POST /resume` (202, delivered async; 409 if queued or finished), `POST /messages {"type":"user_message","message":...}` (picked up on the next step; wakes `idle`, auto-resumes `paused`), `DELETE /sessions/{id}` = cancel, ends `interrupted`. `POST /force_answer` exists. Docs imply the current step finishes before pause takes effect (async); NOT TESTED how long that lag is. SDK handle: `session.pause()`, `.resume()`, `.cancel()`, `.send_message({...})`.

5. **Structured output.** Python SDK: `answer_schema=<Pydantic model>` on `run_session`/`start_session`; the answer is parsed into the model. Raw API: JSON Schema in the `agent.answer_format` override. Do not set both.

6. **Read-only verifier.** Yes: a browser environment in `mode: {"type": "text"}` is read-only by design ("cannot click or type"; reads page text and follows links by URL). Use an inline agent with that environment and no custom tools. Caveat: text mode reads the DOM, not the screen; that is fine for checking field values on our review/confirmation page.

7. **Start URL.** Yes: environment `{"id": "browser", "kind": "web", "start_url": "<url>"}`, inline on the agent or as an override. **Big catch: the browser runs in H's cloud, so it cannot open `localhost`.** Our test form must be on a public URL. Plan: the server serves `testform/` and the API on one port and we expose it with a quick tunnel (`cloudflared tunnel --url http://localhost:8000`, no account needed). Fallback: GitHub Pages is not possible (repo is private); a public static host such as Netlify drop or surge.

8. **Agent View link.** Each session has `agent_view_url` (needs a platform login). For a public link, `POST /sessions/{id}/share` returns `share_url` as a path; prepend `https://agp.eu.hcompany.ai`. Agent View replays finished sessions. How long it lasts: docs do not say (see Security and data page; NOT READ). Treat it as valid for today.

## Other facts that matter

- Pre-built agents: `h/web-surfer-flash` (fast; recommended for quick tasks), `h/web-surfer-pro`. `h/` agents are read-only; we create our own or pass an inline agent with overrides (`agent.tools`, `agent.answer_format`).
- Browser modes: `visual` (default, screenshots, clicks and types; `markdown: true` adds page text to observations) and `text` (read-only).
- Free plan: 3 concurrent sessions. Over the limit the create returns 201 `queued` (not 429) unless `queue: false`. Use `queue: false` so failures are loud. An idle session at the limit can be ended after 120 s to make room.
- Skills: Markdown created with `POST /skills`, attached to an agent by name. Instructions on the agent are a simpler alternative if time is short.
- SDK tool execution is at-least-once: make `ask_user` and `request_approval` idempotent by call id.

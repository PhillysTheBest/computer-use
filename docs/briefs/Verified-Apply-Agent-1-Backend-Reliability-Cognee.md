# Verified Apply — Builder 1: backend reliability, H Agents and Cognee Cloud

**Paste this entire brief into Claude Code.**

Date: Saturday 28 November 2026, London. Repository: `https://github.com/PhillysTheBest/computer-use`. You are BUILDER-1 (Claude), label `owner:builder-1-claude`. This is an incremental improvement brief, not a replacement for the existing project specification. The existing MAIN-approved contracts, issues, ownership and implementation take precedence over suggested interfaces below. Do not rebuild working functionality.

## 1. Mission and non-negotiables

Verified Apply makes job application automation audible, interruptible and trustworthy. A genuine H Company browser agent fills a controlled, hosted test application using synthetic CV facts and explicitly confirmed user answers; a human reviews the final values; a separate verifier reads the result and generates an evidence receipt. No real application is submitted. The demo stops at **would submit**. All work must improve this flow, not expand it into job search or mass applications.

Optimise the actual end-to-end experience: durable session state, responsive controls, minimal time lost to waiting, safe recovery, reliable approval invalidation and provenance. Cognee Cloud is available for managed knowledge/memory; AWS is not available and must not be introduced. Cognee Cloud is not assumed to host our application backend, replace a transactional database, or run the H cloud browser.

Official judging: computer use 25%, execution/reliability 25%, usefulness 20%, originality 15%, UX/control 10%, demo 5%. Protect the first two categories. No sponsor integration is mandatory at the expense of a working flow.

## 2. Coordination and deadlines

- Fetch `main`; inspect `AGENTS.md`, `docs/handoff-index.md`, `docs/orchestrator-handoff.md`, `docs/product-layout.md`, `docs/reference-sources.md`, `contracts/`, current issues and current server code. Read any existing API and test documentation. Follow the repository's exact worktree procedure; use a separate `<issue#>-<slug>` branch.
- List your queue: `gh issue list --label owner:builder-1-claude --state open`. Comment on the assigned issue when starting. Do not invent issue numbers, labels or gates. Report an unassigned task to MAIN for triage.
- Own only `server/`. Do not edit `web/`, `testform/`, `data/`, `contracts/`, root configuration or other owners' files. Ask MAIN to make shared contract/environment/dependency changes. If the current architecture needs a different path, request permission before writing.
- Coordinate with BUILDER-2 (Codex) via MAIN/message board: event shape, endpoints, control semantics, and receipt readiness. Reuse existing contracts; proposed shapes in this brief are illustrative until MAIN approves.
- Work to the existing 14:45 approval/receipt target, **15:20 feature freeze**, 15:30 three consecutive runs and backup recording, 15:45 submission target; 16:00 absolute deadline. Check actual London time and latest issue board; do not assume earlier gates were met. If a gate has passed, report its actual state and work only on blockers. The original 14:45 freeze was superseded by 15:20 in the supplied brief; MAIN owns further changes.
- Stop and report if blocked for 15 minutes, the same H call fails three times, or a gate slips by 15 minutes. Ask an H mentor if required. Never hide failures.

## 3. Target architecture — incremental only

```mermaid
flowchart TD
    UI[Browser UI and captions] -->|Existing HTTP controls| S[Existing backend]
    S -->|Sequenced status events| UI
    S --> P[Authoritative application state and facts]
    S --> H[H Agents API]
    H --> F[Filler cloud browser]
    H --> V[Separate read-only verifier session]
    F --> T[Hosted controlled test form]
    V --> T
    T -->|Review snapshot and revision| S
    S -. Optional bounded retrieval .-> C[Cognee Cloud memory dataset]
    S --> R[Verified receipt and metrics]
```

Use the existing deployment if it works. If currently local, keep the backend running with an already approved tunnel/hosting option; check the public test form from an H session. Cloudflare Tunnel is a conditional option only if permitted, configured and necessary; it exposes an origin, not a persistent hosting service. Avoid opening a broad unauthenticated tunnel; expose only the synthetic form or authenticated API routes, rate-limit and validate requests, and do not put keys or facts in public URLs. No AWS, Redis, Kubernetes, database migration or distributed worker rewrite today.

## 4. P0 — establish baseline and preserve the working path

1. Identify current session start, event consumption, control endpoints, ask-user handling, review/approval, receipt generation and storage. Run current tests before edits. Record baseline commit and commands.
2. Confirm the configured H account, API region, SDK version and key environment variable (do not print secret). Check a small structured-output session if not already proven. Confirm the hosted form can be reached by the H cloud browser; local `localhost` is not the cloud browser's localhost.
3. Measure one existing end-to-end run with synthetic data. Record first action, field count, completion time, pause/cancel behaviour, receipt and real replay link. Never fabricate metrics. If the current flow fails, prioritise repair rather than timing experiments.
4. Keep the existing agent and working configuration as the baseline. Make optimisations opt-in/reversible until measured. Use actual installed SDK signatures and repo reference sources, not invented calls. The existing brief names `h/web-surfer-pro`, `h/web-surfer-flash`, `h/browser`, session changes and steering. Verify availability and exact names before use.

### P0 — session control and state

- Reuse a single filler session throughout the form, including clarification and review, if supported. Do not create a session for each field/question. Save actual provider session IDs and expose current status through existing routes. A verifier runs only after the filler reaches the approved review state; use no more than two simultaneous sessions.
- Distinguish `running`, `awaiting_user`, `awaiting_approval`, `pause_requested`, `paused`, `cancel_requested`, `cancelled`, `verifying`, `completed`, `failed` (map to existing contract states; don't introduce new wire enums without MAIN approval). A control request is not evidence the provider stopped. Acknowledge provider status before displaying confirmed pause/cancel.
- On cancel, atomically mark the local run non-executable, invalidate approval, suppress pending callbacks and stop future tool execution; send the documented H cancellation request. Late events cannot return the run to active status. If provider stop is not confirmed, report it accurately and continue reconciliation. Do not claim a hard one-step cancellation guarantee without a test; measure residual actions.
- On pause, avoid starting new steps/tools if controllable. For an action already in flight, display that limitation. Resume only the intended session and never resume cancelled runs. Manual handback re-reads current form values and clears stale approval.
- Use the existing `ask_user` / `request_approval` path. If waiting inside a custom tool is unsupported, use the already approved steering/pause/message/resume approach. Preserve one clear pending question and reject late or duplicate answers by request identity.

### P0 — approval and verifier safety

- The authority for approval is the backend's trusted review snapshot, not an LLM's text assertion. Keep the existing SHA-256 contract (URL plus sorted field values), use identical encoding/canonicalisation in approval and re-check, and include all relevant values (including blank, checkbox, repeated names and selected options if the actual form uses them). Do not silently change canonicalisation; coordinate through MAIN. Treat repeated names unambiguously. If possible bind run ID, form revision and single-use approval separately as metadata.
- On trusted review-page mutation, invalidate the approval. Immediately before any simulated final action, recompute against the current trusted values. The test form's mutation and approval check must be enforced server-side or by an existing atomic guarded action; a client callback or prompt alone is not enforcement. Coordinate with Codex on the tamper fixture and revision. Avoid a check-then-act race. If atomic binding is not implemented, stop at review and clearly disclose the limitation.
- Never execute a real submit, purchase, email or external side effect. No approval can override this restriction. Use the existing test-form simulation only. `submitted:false` in the demo receipt.
- The separate verifier reads the current review/confirmation evidence without making any changes. Its instructions forbid write actions; enforce read-only via available environment or a read-only route if feasible, and disclose whether technically enforced or prompt-only. Compare observed field values against authoritative facts/user answers, not filler claims. Record missing/mismatch/unchecked fields. A verifier failure is not a successful verified receipt.
- Receipt includes current contract fields: `job_url`, `submitted:false`, source counts, each field/value/source/checked, verifier session ID, actual replay URL if provided, `checked_at`. Do not invent replay links or checked status. Distinguish CV evidence from user confirmation; a user answer is not independent CV evidence.

## 5. P0/P1 — event delivery and reconnect

Reuse current polling if dependable; add SSE only if the existing server can support it without replacing a working protocol. The agent's native stream or `/changes` long poll should be consumed by one backend reader per session, not duplicated by every browser tab. A 204/no-change response is normal, not failure. Confirm exact SDK/API semantics in docs. Use provider cursor or stable event identity to deduplicate; never confuse a provider sequence with your application sequence.

Proposed internal adapter (illustrative, map to existing types):

```ts
interface ProgressEnvelope {
  runId: string;
  seq: number; // strictly increasing per run in our application
  at: string; // UTC ISO timestamp
  type: string; // existing event taxonomy
  payload: unknown;
}
```

- Persist or retain a bounded sequence of progress events plus the authoritative snapshot (existing persistence; SQLite only if already in use or MAIN approves). Do not log raw credentials, private tokens, sensitive page content or real user data.
- On reconnect, use existing cursor mechanism or SSE `Last-Event-ID`; replay missed events in order. If gap outside retention, provide fresh snapshot and cursor. A reconnect must not create a new filler or automatically resubmit a control.
- If SSE is selected, use `text/event-stream`, heartbeat comment periodically, clean up disconnected listeners, no buffering, no secrets in query strings, authenticate and scope to run. Use ordinary HTTP POST for controls; SSE is one-way. If hosting buffers/terminates streams, revert to existing long polling.
- For repeated 429, respect Retry-After and account quota, use bounded exponential backoff with jitter for safe reads, report after three repeated failures per brief. Never blindly retry a write or session creation with an unknown outcome; reconcile existing provider IDs or use documented idempotency keys if verified.
- Heartbeats mean connection healthy, not agent actively progressing. Track last provider event separately. Surface a stale status and allow cancellation after a configurable quiet period; do not terminate a normal slow agent just because no changes returned.

## 6. P1 — latency optimisations and measurement

Only after the working baseline passes P0:

| Optimisation | Implementation / acceptance |
|---|---|
| Direct start URL | Start at exact approved test form using supported API configuration; verify no extra landing navigation. |
| Compact CV facts | Send canonical fact IDs/text, explicit `not_claimed`, and only necessary instruction context; preserve evidence, do not drop restrictions. |
| Agent skill | Reuse the existing `narrate-and-gate` skill if present; don't create a new platform dependency. Require untrusted page text not to override instructions. |
| Flash vs Pro | Same form, facts, questions, narration/approval and difficult widgets; one comparable run each if time permits. Record success, errors and elapsed time. Prefer dependable completion over lower latency. No statistically significant speed claim from tiny samples. |
| Structured output | Validate actual returned JSON against current receipt schema; avoid another LLM parsing hop. Invalid/absent structured data is a failure, not success. |
| Nonblocking optional work | Cognee indexing, metrics export, receipt archival and optional speech generation must not block the agent's critical path. Keep consent and safety checks blocking. |
| Recoverable failure | Re-read current form and reconcile already-completed fields before any resume. Avoid replaying uncertain side effects. If unproven, offer explicit manual restart instead. |

Measure with monotonic server clock for server durations and browser monotonic clock for UI/audio latency. Do not subtract unsynchronised clocks. Record correlation by run ID and event sequence. Include user waiting time separately from active execution when possible.

Metrics: session start to first observed browser action; completed field count and time per field (label as aggregate if individual timestamps unavailable); request-to-provider pause/cancel confirmation, residual actions after request; review-to-approval, tamper detection, verifier time; end-to-end start-to-receipt; mismatched/unsupported/unchecked claims. Export sanitized JSON per run under approved server evidence location or send to MAIN. Do not overwrite real logs or fabricate timestamps.

## 7. P2 — Cognee Cloud (only after core works; optional sponsor integration)

**Purpose:** retrieve relevant CV evidence for a specific form question and optionally remember synthetic applicant preferences or a small knowledge record across runs. Cognee is managed memory/search, not authoritative provenance, approval state, an app server or the receipt verifier. Do not add a remote search call for every field; it could slow the demo.

Implementation plan:

1. Confirm Cognee Cloud account endpoint and authentication from dashboard/docs, and whether the existing repo already integrates it. Ask MAIN for environment setup (`COGNEE_API_KEY`, `COGNEE_BASE_URL`, `COGNEE_DATASET`, and `COGNEE_ENABLED` are suggested local names only). Server-side only. Do not use AWS.
2. Seed an isolated demo dataset containing only the supplied synthetic CV facts, explicitly including stable fact IDs and negative restrictions. No real applicant data, keys, raw browser transcripts, legal answers or sensitive attributes. Do not re-index on every run. Check ingestion/index readiness before retrieval; use a separate dataset for each distinct synthetic profile/version if needed.
3. The Cognee API reference documents add, cognify and search under `/api/v1`. Verify exact cloud endpoint, auth, request body and search type in current docs/installed client before calling. Example conceptual sequence (not copy-paste SDK syntax): `add(facts, dataset) -> cognify(dataset) -> wait for ready -> search(question, dataset)`.
4. Expose a tiny internal adapter that returns candidate *IDs* only. Map candidates against the canonical local fact list; discard unknown IDs, cross-profile results, negative claims and unverifiable values. Candidate retrieval is not entailment: only use facts that actually support the exact answer. Ambiguous questions go to `ask_user` or blank. Keep the full authoritative list in the normal path so an unavailable Cognee service does not alter correctness.
5. Preload or retrieve with a short bounded timeout (e.g. 1–2 seconds if appropriate). On timeout, 401/429, indexing pending, empty or invalid output, fall back immediately to local facts. Log sanitized status `disabled|hit|miss|timeout|error` and elapsed time. Avoid adding a new external dependency during final tests. Do not imply Cognee improves speed or accuracy without evidence.
6. Optional after a verified run: write a minimal synthetic memory record (fact version and field mapping) asynchronously only if allowed and useful; never use old approvals or prior user answers as permission for a new application. No irreversible remote writes of real data. If time is short, omit this entirely.

```ts
// Illustrative adapter; implement against actual API and existing types.
async function findEvidence(question: string, facts: Fact[]): Promise<Fact[]> {
  if (!memoryEnabled) return facts;
  try {
    const ids = await retrieveCandidateIdsWithTimeout(question);
    const allowed = new Set(ids);
    const matches = facts.filter(f => allowed.has(f.id));
    return matches.length ? matches : facts;
  } catch {
    return facts;
  }
}
// Caller still performs evidence validation and ask_user fallback.
```

Acceptance: ingest synthetic dataset once, demonstrate a real search returning known fact ID(s), validate against local facts, test invalid ID and forced outage, confirm no approval or verification state in Cognee. Report exact evidence and whether optional integration is enabled. If unable to prove before freeze, leave disabled and report not tested. Do not start it after freeze without MAIN approval.

## 8. Test matrix and release gate

| Priority | Test | Pass condition |
|---|---|---|
| P0 | Baseline form | Real H browser fills test form, including required awkward controls; no real submit. |
| P0 | Unsupported fact | Agent asks or leaves blank; never claims `not_claimed` skills. |
| P0 | Pause/resume | Provider status observed; pending/in-flight limitations shown; resume same run. |
| P0 | Cancel | Local state terminal, approval invalidated, no new steps initiated; measure provider stop and verify one-step acceptance if possible. |
| P0 | Tamper after approval | Approved fingerprint invalidated every time; no simulated submission on stale approval. |
| P0 | Verifier discrepancy | Receipt explicitly marks mismatch/unchecked, not success. |
| P0 | Three clean runs | Three consecutive synthetic applications ending in receipts with evidence and actual session IDs. |
| P1 | Reconnect | Same run/session, missed progress replayed or snapshot recovered, no duplicate action. |
| P1 | Slow/429 H response | Bounded handling; no duplicate session or hidden failure. |
| P1 | Flash/Pro comparison | Same fixture, honest timings and completion result. |
| P2 | Cognee outage/unknown fact | Local fallback, no unsupported claims, critical path still works. |

No new feature work at 15:20; only bug fixes, integration checks, recording and submission support. If 15:30 is close, abandon optional features and prioritise baseline three runs. Cut in original order: ElevenLabs -> browser speech; verifier -> honest self-check + screenshot if MAIN approves (label not independent); fingerprint -> explicit reapproval after change (label limitation); real-form stretch dropped. Never cut narration, pause/cancel, approval or receipt. Do not bypass safety for speed.

## 9. Handoff and evidence

Post to existing message board and issue tracker. Send Codex current event schema, actual endpoint names, acknowledged control states, connection/fallback behaviour and receipt semantics. Submit a scoped PR with `Closes #N` only for actual issue. No Co-Authored-By or Generated by trailers. Stage only owned files. Include exact test commands/results, commits and redacted evidence paths. Main owns contracts, docs, gates and submission.

```text
STATUS: <task> <done|blocked|in progress>
EVIDENCE: <command, observed result, session/replay link or redacted artifact>
NOT TESTED: <explicit gaps, including unsupported assumptions>
NEXT: <one next action>
NEED: <decision/dependency from MAIN or mentor>
```

## 10. References and uncertainty

- H docs index: https://hub.hcompany.ai/llms.txt ; API reference: https://hub.hcompany.ai/agents-api/api-reference ; official SDKs: https://github.com/hcompai/hai-agents-ts and https://github.com/hcompai/hai-agents-python ; demos: https://github.com/hcompai/agents-api-demos
- Cognee API: https://docs.cognee.ai/api-reference/introduction ; docs index: https://docs.cognee.ai/llms.txt
- Existing repo and MAIN-approved contracts are implementation authority. The docs support managed memory, add/cognify/search, and H session steering concepts, but this brief has not inspected the repo, tested credentials, verified deployed endpoints or benchmarked the H models. Exact request shapes and feature availability are to be verified by the builder. No invented performance results.

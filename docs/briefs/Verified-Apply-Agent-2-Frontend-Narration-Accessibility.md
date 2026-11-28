# Verified Apply — Builder 2: frontend responsiveness, narration and accessible control

**Paste this entire brief into Codex.**

Date: Saturday 28 November 2026, London. Repository: `https://github.com/PhillysTheBest/computer-use`. You are BUILDER-2 (Codex), label `owner:builder-2-codex`. This is an incremental improvement brief, not a replacement for the MAIN-approved project spec, current contracts or issue board. Preserve existing working functionality and avoid a rewrite.

## 1. Mission

Verified Apply is an application agent users can hear, stop and trust. A genuine H Company cloud browser fills a controlled synthetic job form using CV evidence; the user can hear and read its actions, correct answers, pause or cancel it, review exact values and approve; a separate verifier produces an evidence receipt. Job application forms are especially burdensome for people with dyslexia, low vision, keyboard-only interaction and people who use English as a second language. The experience should be calm, transparent and genuinely controllable, not merely a flashy dashboard.

Optimise responsiveness and accessibility. Improve time to first visible feedback, narration clarity, controls and recovery from network delays. Cognee Cloud is available, but Builder 1 owns memory integration. Do not introduce AWS or call Cognee directly from the browser. No secrets, real applicant details, real submissions or real email. The test-form flow stops at **would submit**.

Official judging: computer use 25%, technical execution/reliability 25%, usefulness 20%, originality 15%, UX/user control 10%, demo clarity 5%. Prioritise proven behaviour over additional features.

## 2. Ownership, coordination, deadlines

- Fetch `main`, inspect `AGENTS.md`, `docs/product-layout.md`, `docs/handoff-index.md`, `docs/orchestrator-handoff.md`, `contracts/`, current issues and existing web/test-form code. Follow worktree instructions and branch `<issue#>-<slug>` for actual assigned issue.
- `gh issue list --label owner:builder-2-codex --state open`. Comment when starting and use existing tracker/message board. Do not invent task numbers.
- Own `web/`, `testform/`, `data/` only. Do not edit `server/`, `contracts/`, `docs/`, root config or another builder's work. Ask MAIN to approve contract, shared dependency or environment changes. Stage only owned files.
- Obtain current API/control/event schemas from Builder 1 through MAIN. Proposed component interfaces below are conceptual, not new contracts. Reuse existing transport and UI framework. Do not create mock success responses to cover unavailable backend integration.
- Existing gates: 14:45 approval and receipt target; **15:20 feature freeze**; 15:30 three clean runs and backup recording; 15:45 submission target; 16:00 hard deadline. Check actual time and issue state. If a gate has passed, report it; prioritise blockers. No new features after freeze without MAIN approval.
- Stop and report when blocked for 15 minutes, same H call fails three times or gate slips 15 minutes. If the backend is blocked, use the existing test fixtures for unit UI work and label them as fixtures, not live evidence.

## 3. Target user experience (one screen, existing layout)

Keep the existing layout if already built. The following is a checklist, not a redesign requirement.

```text
VERIFIED APPLY          Connection: connected / reconnecting
Job link + Start        Agent: running / awaiting answer / paused / ...

[Live H Agent View or existing cloud browser preview]

Current intention: Filling job title from CV fact f3
[Pause / Resume] [Cancel] [Mute narration] [Repeat last message]

Activity (captions, timestamp, source)
  14:xx:xx  Filling job title from CV fact f3
  14:xx:xx  Question: Do you have the right to work in the UK?

[Focused clarification input or review panel when needed]

Receipt (only after actual result; show errors and mismatches)
```

User control is always visible. Do not gate essential controls behind animation, overlays or audio. No automatic approval. A progress display must reflect genuine received events; no fabricated percentage, fake checkmarks or guessed agent actions. If total fields unknown, show count of observed completed fields and current phase instead of percentage.

## 4. P0 — keyboard controls, focus and cancellation

Preserve Space = pause/resume, Esc = cancel, Enter = approve only in active review (per project brief). Add visible accessible buttons with matching actions. These shortcuts operate when the Verified Apply app has focus; do not claim they intercept keystrokes inside a cross-origin H Agent View iframe, other browser tab or OS. Explain this if necessary. Test actual browser focus behaviour. Ensure all controls remain reachable by Tab and have accessible names.

- Space must type normally in text inputs, textareas, contenteditable controls and operate native focused buttons normally; avoid double firing. Esc cancellation must be available from the app during an active run, without unexpectedly swallowing native widget dismissal (document behaviour and provide a clearly reachable cancel button). Enter must never approve while typing an answer or outside a valid visible review. Handle native button activation without duplicating global listeners. Ignore repeated keydown and IME composition for global commands. Use current state, not a stale callback closure.
- On user pause/cancel, send existing backend request promptly; UI immediately shows *Pausing…* or *Cancelling…* until provider confirmation. Do not display final stopped state just because HTTP request was accepted. If failure, expose it, keep safe local state and allow a clear retry of the same control where backend supports it. Never automatically resume or start a new run on reconnect.
- Stop or pause speech promptly on cancellation/pause. Do not use a long audio queue to delay a control request. Cancellation invalidates local approval UI immediately. Backend remains enforcement authority. Late progress must not make a cancelled run look active.
- Clarification: focus a labelled input, expose question as text, allow answer typing and explicit Send; announce once. Preserve typed value across network interruption if safe. Do not treat placeholder or default as a user answer. No preselected right-to-work or eligibility answer. On return, focus the relevant next status/control without trapping the user. Never overwrite user edits silently.
- Manual takeover and handback: use existing supported H interaction path. Show that direct editing in external browser needs proper focus/session permissions. Re-read changed form values, revoke old approval, reflect provenance accurately. If takeover is unimplemented, label not supported rather than simulate it.

### Focus and screen-reader rules

Use semantic buttons, form labels, headings, accessible status text and visible focus rings. No information by colour alone. Use `role="status"` / `aria-live="polite"` for concise meaningful updates; avoid announcing every rapidly changing timer. A blocking question or error may use assertive announcement sparingly. Keep full transcript readable and navigateable, but do not flood screen readers by making the whole log live. Offer mute and text-only mode to prevent competing narration with screen readers. Check keyboard-only flow and browser zoom at 200%; do not claim WCAG compliance or user validation from a quick check.

## 5. P0 — narration and captions

Browser speech synthesis is the default fallback and should remain viable offline from ElevenLabs (browser voice availability may still depend on platform/network). Use current implementation if working. Narration must be based on genuine agent intention/action events, not fabricated from an estimated progress bar. Max 12 words for routine narration lines where possible; clarification/review content must be complete and understandable, not truncated.

### Safe controlled overlap

The previous performance recommendation was non-blocking narration, but this project's accessibility promise requires users to hear intent and have a meaningful opportunity to stop **before** consequential actions. Do not optimise that away.

```text
Routine step (only when supported):
  receive intent -> caption immediately -> speak -> safe reversible action
  overlap limited work only if user can interrupt meaningfully

Question/review/approval:
  receive -> caption + speak -> wait for user -> explicit control request
  no inferred approval, no progression until required answer/approval
```

- If the H stream provides an event only after an action, label narration as retrospective (e.g. "Filled job title"), not pre-action. Ask Builder 1 to confirm event timing and whether existing custom tools allow a genuine pre-action gate. Do not claim all steps are narrated before execution unless tested. Preserve blocking narration/approval paths rather than weakening user control.
- Caption every narration line in a timestamped log, even with audio off. Deduplicate by run/event sequence on replay. Keep current intention distinct from last completed action. Never narrate credentials or unsupported private claims. Synthetic demo data only.
- Implement a small speech queue with one active utterance. Use bounded queue and prevent stale narration backlog, but retain all captions. For routine events, coalesce redundant status chatter only if it doesn't remove required narration/evidence; if every step must be spoken, slow the agent or keep the queue rather than silently dropping required lines. Blocking questions and review cannot be coalesced or skipped. Measure whether audio falls behind agent actions.
- `speechSynthesis.cancel()` on cancel or explicit stop; pause/resume existing speech or restart current message clearly if needed, no stale announcements after cancellation. Handle `onend`, `onerror`, voice availability, and unsupported browser. Require user gesture for initial audio where browser autoplay rules demand it; visual captions always work. Provide mute/unmute and repeat last message if quick. On unmount clean up speech and handlers.
- Do not bind the H action loop to remote speech completion for routine reversible work unless required for meaningful consent. Do not fire new actions automatically from speech callback. User decisions go through explicit backend controls.

Illustrative browser adapter (fit existing framework; not a full queue):

```ts
function speakLine(text: string, onDone: () => void, onError: () => void) {
  if (!("speechSynthesis" in window)) { onError(); return; }
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.rate = 1;
  utterance.onend = onDone;
  utterance.onerror = onError;
  window.speechSynthesis.speak(utterance);
}
```

Protect callbacks against stale run IDs and speech generation tokens; cancelled utterances can still emit events. Avoid duplicate utterances on React development remounts/reconnect. Use readable captions on all paths.

## 6. P0 — approval UX and tamper fixture

- Present actual review field names and values, evidence source IDs or `told by you`, and blanks. Summary counts derive from real field records (not the illustrative 41/34/5/2 numbers unless actual data matches). Make review readable and keyboard accessible. User can review every answer through text; optional speech of values on demand. Keep focus on review heading or first review control, never auto-approve.
- Enable approval only after current review is loaded, no pending clarification and valid backend-provided snapshot/revision. Send existing approval request for exact review identity. Do not trust a frontend-generated hash by itself; Builder 1 owns authoritative enforcement. Disable double clicks/repeated Enter while pending. If stale, display why and require fresh review and explicit approval. Never imply prior approval applies to changed values.
- Maintain existing test form with mouse-only date picker, unlabelled control, one missing CV answer, review/confirmation and tamper switch. Do not accidentally simplify the target's accessibility challenges away; these fixtures intentionally represent difficult interfaces. Our own control UI must be accessible. Keep fixture UI clearly marked synthetic and do not send real applications.
- Coordinate tamper switch with Builder 1: use actual page mutation/revision, not cosmetic state. Mutate a test value after approval; backend must invalidate it; test form must not simulate final action on old fingerprint. If the test form is owned here but guarded final endpoint lives in server, request Builder 1 implement authoritative check. No direct frontend bypass or fabricated confirmation.
- Final state should say **Would submit — no application sent**. Receipt can be verified, partially checked or failed. Do not equate reviewed with verified.

## 7. P1 — transport, feedback and reconnect

Prefer the current working transport. If Builder 1 adds SSE, subscribe to the agreed endpoint using standard `EventSource` or existing client library. If current polling is stable, keep it; do not independently introduce a second stream. Browser controls use existing HTTP endpoints. Confirm credentials/session scoping and CORS; no secret in client bundle or URL. Use actual event schema and state snapshots from Builder 1.

- Maintain last event cursor/sequence per run; ignore duplicate events and events from old run IDs. On reconnect ask for missed events or fresh snapshot according to backend contract. Do not start another agent session. Avoid replaying old audio after reconnect; restore captions and speak current blocking question/status if appropriate. Show reconnect banner, not fake agent failure.
- Differentiate transport connected, agent running, waiting for user, waiting for approval, provider slow/stale, pause requested, paused, cancel requested, cancelled, verifying and finished using actual supported states. A heartbeat confirms connection, not agent progress. Display last genuine update time. Keep controls available where supported, and provide error feedback if control cannot reach backend.
- Keep transcript append operations efficient (bounded visible history or simple scroll, no forced focus on every update). Avoid expensive animations and unnecessary full-page rerenders. Do not auto-scroll while user reads older captions; provide jump-to-latest if needed.
- Loading: immediate start-pending feedback, then actual run ID and state. Show current stage and fields completed; use indeterminate progress if no total. Do not claim a time estimate based on unknown H latency.

## 8. P1 — receipt presentation and downloadable audit record

Use actual current receipt contract. Display job URL, `submitted:false`, counts, source, each field/value/checked status, checked timestamp, and real verifier session/replay link (when supplied). Separate CV evidence, explicitly told-by-user answers and blanks; never mark self-check as independent verification. Show mismatches and unchecked fields plainly. No green success banner when verification failed or missing. Include caveat if verifier is prompt-only read-only rather than technically enforced, if MAIN requires it.

Add **Download receipt (.json)** only if trivial and compatible with existing code. Use the actual receipt from backend, not regenerated values. Optional CSV or print view is not required. Blob URL cleanup after download; no secret or session authentication token in output. Display replay links only from trusted backend, use safe external links. The demo must use fake data, and public recording must not show keys.

```ts
// Illustrative client-side JSON download; use real received receipt.
function downloadReceipt(receipt: unknown) {
  const url = URL.createObjectURL(new Blob([JSON.stringify(receipt, null, 2)],
    { type: "application/json" }));
  const a = document.createElement("a");
  a.href = url;
  a.download = "verified-apply-receipt.json";
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
```

## 9. P1 — UI performance instrumentation

Measure rather than claiming speed. Use `performance.now()` for client intervals. Correlate run ID and event sequence with backend metrics, but do not subtract browser clock from server clock. Record start click to first meaningful status; intent event receipt to caption render and speech start (where observable); speech queue delay and duration; pause/cancel key to UI pending feedback and confirmed provider status event; reconnect recovery time; receipt display time and actual status. Record user wait separately from automation if possible. Avoid instrumentation altering control latency. No fabricated data, no analytics export of real PII. Send redacted run summaries to MAIN, include failed runs as well as successful ones.

## 10. P2 — ElevenLabs (only if authorised and time permits)

Creator access is confirmed by the human, but current credentials/remaining quota and API behaviour are not tested. The original brief places ElevenLabs after the 15:30 gate; because feature freeze is 15:20, this means **do not implement new ElevenLabs features unless MAIN explicitly reopens scope after the core runs and permits it**. Keep browser speech as default. No STT, voice cloning, full conversational agent or new provider if not approved.

If authorised before submission: use a server-side ElevenLabs proxy owned by Builder 1; never expose API key in browser. Request short routine narration audio from existing backend, cache safe generic phrases keyed by text/voice/model, do not persist applicant-specific content; use bounded timeout and fallback to browser speech on error, unavailable voice or slow network. Audio cancellation uses pause/abort and clears current playback. Ensure no two voices speak at once. Captions never wait for provider audio. Do not weaken pre-action consent or introduce remote calls in critical approval path. Measure actual audio latency; do not promise speedup. Docs: https://elevenlabs.io/docs/eleven-api/quickstart and https://elevenlabs.io/docs/api-reference/text-to-speech/convert.

Cognee Cloud: no new frontend dependency. If Builder 1 implements optional memory, display provenance from canonical CV fact IDs, not from a generated Cognee answer. Only show a memory status if the backend already exposes a truthful result and MAIN agrees. No AWS or unrelated cloud migration.

## 11. Testing and acceptance

Use existing framework/tooling; do not add heavy dependencies late. Run lint/typecheck/test/build commands as actually defined by repo. Add focused tests for keyboard scoping and receipt/approval state where quick. Use synthetic fixture only.

| Priority | Scenario | Pass condition |
|---|---|---|
| P0 | Keyboard-only user | Can start, pause/resume, answer, review, approve and cancel without mouse in our app; document external browser limitations. |
| P0 | Space / Enter inside input | Normal editing, no accidental pause or approval; native button activation not duplicated. |
| P0 | Esc during run | Sends cancellation once, shows pending and then actual acknowledged state; speech stops. |
| P0 | Missing CV answer | Spoken and visible question, focus input, explicit answer marked user-provided. |
| P0 | Mute / unsupported speech | Captions and controls continue; no stuck run. |
| P0 | Tamper | Old approval invalidated on actual mutation; re-review required; no simulated submission on stale snapshot. |
| P0 | Receipt mismatch | Honest unchecked/mismatch status, not verified success. |
| P0 | Three full live runs | Real H execution and actual receipts, no real submit; evidence for MAIN. |
| P1 | Network drop/reconnect | Same run ID, no duplicate session/actions or repeated old narration. |
| P1 | 200% zoom / focus | No essential controls obscured; sensible focus order; visible labels. |
| P1 | Receipt download | Download matches received receipt exactly. |
| P2 | ElevenLabs timeout | Browser speech fallback; no overlap or lost control (only if implemented). |

At freeze, stop enhancements. Help MAIN run three full applications, capture actual H Agent View and receipt, test tamper and cancellation, and record backup demonstration. A fixture-only frontend test is not evidence of live H execution. The original cut order remains: ElevenLabs -> browser speech; verifier -> honest self-check + screenshot only if MAIN approves; fingerprint -> reapproval on every change with limitation disclosed; drop public real-form stretch. Never cut narration, pause/cancel, approval or receipt.

## 12. Demo preparation and handoff

One laptop is enough for application UI, Agent View and receipt; second laptop may be used to monitor backend, not required for customer story. No phones required unless useful for recording. Show a realistic synthetic CV and test form, one unsupported question, keyboard pause/resume, a tamper-induced reapproval, then actual verified receipt and replay. Actual execution may exceed 60 seconds; prepare genuine backup recording with timestamped evidence, clearly identify recorded vs live. Keep keys and personal data out of recording.

Open scoped PR with `Closes #N` for actual issue. No Co-Authored-By or Generated by trailers. Stage only owned files. Send MAIN actual screenshots, test commands/results, remaining limitations, and event/control integration issues. Do not claim accessibility compliance, pre-action narration, exact-screen security or reliability without evidence. A URL+field fingerprint proves only bound values, not every pixel of the screen.

```text
STATUS: <task> <done|blocked|in progress>
EVIDENCE: <command, actual result, redacted screenshot or run link>
NOT TESTED: <explicit gaps>
NEXT: <one next action>
NEED: <contract/endpoint/decision from MAIN or Builder 1>
```

References: existing `contracts/`, `AGENTS.md`, product layout and event brief; H API https://hub.hcompany.ai/agents-api/api-reference ; browser speech API https://developer.mozilla.org/en-US/docs/Web/API/Web_Speech_API ; SSE https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events ; Cognee Cloud docs https://docs.cognee.ai/api-reference/introduction. This brief is based on the supplied project and optimisation discussion, not an inspection of the current repo. Verify implementation, SDK capabilities, event timing, deployed access and browser behaviour before reporting done.

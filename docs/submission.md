# Submission: Verified Apply

Submit at showcase.hcompany.ai/submit before **16:00 sharp** (London). Paste the sections below.

## Name
Verified Apply

## One line
A job application agent you can hear, stop and trust: it fills a real form on screen, speaks every step, claims only what your CV proves, and submits only after you approve the exact screen.

## Problem
Long application forms lock people out: dyslexia, low vision, keyboard-only use, English as a second language. Computer-use agents do not fix this yet. The CHI 2026 A11y-CUA study (arxiv.org/abs/2602.09310) found the best agent completed 78.3% of tasks by default, 41.67% keyboard-only and 28.3% with a magnifier, because the user cannot see what the agent is doing. (These figures are from the paper, not from our testing.)

## What it does
1. An H agent (`h/web-surfer-pro`, `h/browser` cloud environment) opens the application form and fills it field by field from a CV held as facts with ids.
2. Before each step it says one plain line (at most 12 words), shown in a timed on-screen log and spoken (ElevenLabs, browser speech as fallback).
3. When the CV cannot answer a field (right to work), the agent calls our `ask_user` tool and waits; the user answers by keyboard. Anything the CV does not prove is "not claimed" and never typed.
4. Space pauses, Esc cancels, and the user can watch the agent's live browser.
5. On the review page the agent calls `request_approval`. The approval is bound to a SHA-256 fingerprint of the page address and field values; if the page changes (tamper switch), the approval is void and it asks again. Submit is blocked server-side until a matching approval exists.
6. A second, read-only H session opens the confirmation page in text mode and reads every value back. The server joins that with the filler's field records into a receipt: field, value, source (CV line or "told by you"), checked, plus the public replay link.

## How it uses the H Agents API
- Two sessions per run: a filler with two custom local tools (`ask_user`, `request_approval`) that block inside the SDK's tool loop until the human acts, and a read-only verifier with structured output (`answer_format`).
- Live steering: pause, resume and cancel map to H session steering; step events from `get_session_changes` drive the narration.
- Proof: the public share link of the filler session goes into the receipt.

## Evidence (all from live runs today)
- Full run, filler 99bf3d0a + verifier 66999738: ask_user answered, pause 12 s with no narration, approval, submission accepted by the fingerprint check, receipt VA-PSYSVV, submitted=true, 8/8 fields checked. Replay: https://agp.eu.hcompany.ai/share/api/v1/trajectories/99bf3d0a-d939-4fa9-ae59-532b2ad9a7c1
- QA, three runs in a row: receipts VA-OK16HN, VA-8BHLU0, VA-GDSRGJ, each 8/8 checked; Chrome rendered the receipt. Replay of run 3: https://agp.eu.hcompany.ai/share/api/v1/trajectories/29450690-180c-4d15-b081-e300bcc19762
- Tamper: changing a value on the review page rejected the approval as "page changed" and the agent asked again (session 49d5c630).
- Esc during a question: the session was interrupted, the state stayed "cancelled" and the slot was freed (session 6429edda).
- Tests: <fill in the final `pytest server/tests` count and `scripts/check.sh` result on the submitted commit>.

## What is real and what is not
- The demo form is our own test form (with traps: a mouse-only date picker, an unlabelled button, a field the CV cannot answer). <If the job-URL stretch lands: one real public company form, filled and stopped before Submit, never submitted.>
- The CV is fake. No real application is ever submitted.
- Known limitation: <fill in, e.g. Esc pressed in the first seconds, before the browser boots, may not stop the H session; fix status>.

## Reused code (declared)
All ported code is from **hcompai/computer-use-agents-demos (MIT)**; each ported file keeps the MIT notice. Full list with dates in `docs/reuse-log.md`.
- `server/filler.py`: `examples/_shared.py` `browser_env()` and the long-poll event tailer; `examples/counterfeit_detection/main.py` `_run_watched()` (transport-error retry); `examples/qa/shared.py` `_parse_skill_file()`.
- `server/gate.py`: `examples/counterfeit_detection/local_tools.py` `build_record_tool()` (the `@tool` local-tool pattern).
- `server/verifier.py`: `examples/qa/shared.py` `build_reviewer_agent()`; `examples/extract_anything/functions/_common.py` `run_extraction()` / `parse_answer()`.
- Ideas only, no code: Nori ("not claimed" provenance), JobAgent (review-before-submit layout), Donna (visible speaking indicator).

## Team
<names and GitHub logins>

## Links
- Repo: https://github.com/PhillysTheBest/computer-use
- Backup recording: <link>
- Replay: see Evidence

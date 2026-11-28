# Orchestrator handoff: Verified Apply

Nov 28, 2026

## Read first (30 minutes, in this order)

**Every agent reads items 1 to 5 before writing code, then writes its answers to `docs/h-notes.md`.** Start from the docs index, because page paths differ between sections of the H docs.

| # | Page | Why | Time |
| --- | --- | --- | --: |
| 1 | [Docs index](https://hub.hcompany.ai/llms.txt) | Lists every page. Use it to find exact paths for the rows below. | 2 min |
| 2 | [Quickstart](https://hub.hcompany.ai/computer-use-agents/quickstart) | Key, environment, agent, session, polling. Get one hello run working. | 8 min |
| 3 | [Agents overview](https://hub.hcompany.ai/computer-use-agents/agents/overview) | An agent is a saved config of environment, model, skills and instructions. The `h/` agents are read-only. | 4 min |
| 4 | [Skills overview](https://hub.hcompany.ai/agent-api/skills/overview) | A skill is Markdown instructions, created once and attached to an agent by name. | 4 min |
| 5 | [Environments overview](https://hub.hcompany.ai/computer-use-agents/environments/overview) | The built-in browsers such as `h/browser`, and how to create your own. | 4 min |
| 6 | Custom tools (path in the index) | How the agent calls our functions. Needed for ask-user and request-approval. | 4 min |
| 7 | Sessions: steering and `/changes` (path in the index) | Pause, resume, `send_message`, cancel, long-poll events, Agent View replay, limits. | 6 min |
| 8 | [API reference](https://agp.hcompany.ai/share/docs) | Exact fields when a call fails. Read on demand. | on demand |
| 9 | [Coding-assistant skill page](https://hub.hcompany.ai/computer-use-agents/coding-skills) and the repo `hcompai/computer-use-agents-demos` | Install the official `hai-agents` skill into your own agent so it writes correct SDK code. | 5 min |
| 10 | Browser profiles and vaults; Desktop local control | Skim only. We do not use sign-in or desktop mode by default. | 2 min |

**Already known, verify while reading**

- EU base URL `https://agp.eu.hcompany.ai/api/v2` (US: `https://agp.hcompany.ai`). Auth is a bearer key from `platform.eu.hcompany.ai/settings/api-keys`. The quickstart names it `H_API_KEY`; the kickoff deck said `HAI_API_KEY`. Use whichever the SDK reads.
- Pre-built agents: `h/web-surfer-flash`, `h/web-surfer-pro`, `h/holo-code`, `h/holo-desktop`. Pre-built environment: `h/browser`.
- Poll events with `/api/v2/sessions/{id}/changes?wait_for_seconds=25`; a 204 means nothing new.
- Free plan: 3 concurrent sessions. Extra sessions fail with 429.

**Questions the reading must answer (write answers in `docs/h-notes.md` before task T4)**

1. What is the key variable name and base URL the SDK or CLI actually uses?
2. Can a custom tool hold a run open until the user answers? If not, what is the steering fallback?
3. Which event types does `/changes` emit per step, and do they carry a plain-text description of the intent?
4. How do pause, resume, `send_message` and cancel behave mid-step?
5. How do we request structured output (the answer schema) for the receipt?
6. Can the verifier session be read-only (an agent with no write skills)?
7. Can we set the start URL to our test form?
8. Does the Agent View link work for a finished session, and how long does it last?

## Start-off prompt for the orchestrator

**Paste this into the orchestrator agent together with this document.** It has about 3.5 hours: hacking ends at 16:00 and submissions close at 16:00 sharp.

```
You are the orchestrator for a hackathon build called Verified Apply: a job application
agent on the H Company Agents API. This document is the spec. Read all of it first.

1. Read the "Read first" pages yourself (15 minutes) and write docs/h-notes.md with
   answers to its eight questions.
2. Create the repo skeleton from "Agent roster" and the shared contracts file from
   "Contracts" before assigning any work.
3. Start the worker agents. Each gets this document, its own row of the roster, and only
   its own tasks from "Task line-up".
4. Track the gates in "Gates". Report to the human at 13:00, 14:00 and 14:45 in the
   format in "Rules". Freeze features at 14:45.
5. Do not do a worker's task yourself unless that worker is blocked for 15 minutes.
6. If a gate fails, apply the cut line in order. If custom tools cannot wait for the
   user, switch to steering and tell the human.

Hard rules: fake data only; never submit a real application; no secrets in chat or in
git; no attribution lines in commits or pull requests; write "not tested" for anything
you have not run.
```

## Project description

**Verified Apply is a job application agent that fills a real application form on screen, speaks every step, claims only what the CV proves, and submits only after the user approves the exact screen.** It is aimed at anyone, and especially people for whom long forms are a barrier (dyslexia, low vision, keyboard-only use, English as a second language).

**What the user does**

1. Opens the app with a fake CV already loaded as a list of facts, each with an id.
2. Pastes a job link and says or types "apply".
3. Hears one short line before each step while the filler agent works the form. An on-screen log shows the same lines.
4. Answers aloud or by key when a field is not in the CV. The answer is saved as "told by you".
5. Presses Space to pause, Esc to cancel, or types into a field and hands control back.
6. Hears a summary on the last screen (fields from the CV, from the user, left blank) and presses Enter to approve. The approval is tied to the page address and the field values; if either changes, the agent asks again.
7. Hears the verifier read back the confirmation and sees a receipt table: field, value, source (CV line or user), checked, replay link.

**In scope**

- One flow end to end on a test form we host, built with traps: a mouse-only date picker, an unlabelled button, one field the CV cannot answer, a review page and a confirmation page.
- Narration through browser speech, with captions.
- Key controls: Space, Esc, Enter.
- Approval tied to the page fingerprint, with a switch that tampers with the review page to prove the approval cancels.
- A separate read-only verifier session and a receipt.

**Out of scope for today**

- Job search, resume tailoring, cover letters, networking, mock interviews.
- Logins, vaults, captchas and any real submission.
- Desktop mode and subagents.
- Stretch only, after the 15:30 gate: ElevenLabs voice, speech-to-text, one real public form stopped before submit.

**Done means**

- Three full runs in a row on the test form, each ending in a receipt.
- The tamper switch cancels the approval every time.
- Esc stops the agent within one step.
- A recorded backup run and the Agent View replay link exist.
- It is submitted on the showcase page before 16:00.

## Contracts

**These shapes are the only things the workers must agree on. Put them in `contracts/` first, and change them only through the orchestrator.** The names are proposed; adjust them after reading the H docs.

**Facts from the CV** (`contracts/facts.json`). A fact the CV cannot prove goes in `not_claimed`, and the agent must never type it.

```json
{
  "facts": [
    {"id": "f1", "kind": "role", "text": "Backend intern at ExampleCo, Jun to Aug 2025", "source": "cv:line 12"}
  ],
  "not_claimed": ["Kubernetes", "Team lead experience"]
}
```

**One record per form field**

```json
{"field": "Job title", "value": "Backend intern", "source": "f1", "status": "filled"}
```

`source` is a fact id, `"user"` or `"blank"`. `status` is `filled`, `asked` or `blank`.

**Tools the agent calls (both run in our app and wait for the user)**

```json
ask_user({"field": "Right to work in the UK", "question": "Do you have the right to work in the UK?"})
  -> {"answer": "yes"}

request_approval({"summary": "41 fields: 34 from CV, 5 from you, 2 blank", "fingerprint": "sha256:..."})
  -> {"approved": true}
```

**Fingerprint.** SHA-256 of the page address plus the field values as sorted `name=value` lines. On our test form the page posts its current values to the app, which recomputes the hash when the user approves. If it differs, the app returns `approved: false` and the agent asks again. If this cannot be built in time, the fallback is "ask again after any page change".

**Receipt** (structured output of the verifier session)

```json
{
  "job_url": "http://localhost:5173/form",
  "submitted": false,
  "counts": {"from_cv": 34, "from_user": 5, "blank": 2},
  "fields": [{"field": "Job title", "value": "Backend intern", "source": "f1", "checked": true}],
  "verifier_session": "<session id>",
  "replay_url": "<Agent View link>",
  "checked_at": "<ISO time>"
}
```

**Narration rules**

- Speak one plain line of at most 12 words before each step, for example "Filling job title from CV line 3".
- Speak only when the intent changes. Keep at most 2 lines queued and drop stale ones.
- Every spoken line also appears in the on-screen log with a time, so the audio can be captioned.

## Task line-up

**Fifteen tasks across four agents; the first gate is at 13:00 and features freeze at 14:45.** Owners: **ORC** orchestrator, **PLAT** platform worker, **APP** app and screen worker, **DATA** data, test form and QA worker.

| ID | Task | Owner | Needs | By | Done when |
| --- | --- | --- | --- | --: | --- |
| T0 | Read the "Read first" list and write `docs/h-notes.md` | all | none | 12:50 | The eight questions have answers, or are marked unknown. |
| T1 | Repo skeleton, `contracts/`, `.env.example` | ORC | none | 12:40 | Folders from the roster exist and the contracts files are committed. |
| T2 | Hello run: one agent on `h/web-surfer-pro` opens a URL and returns structured output | PLAT | T1 | 13:00 | A session finishes and returns the answer; we have its replay link. |
| T3 | Test form (static pages): form, review, confirmation; mouse-only date picker; unlabelled button; a field the CV cannot answer; a tamper switch on the review page | DATA | T1 | 13:00 | The form opens locally and the tamper switch changes a value after load. |
| T4 | Filler agent fills the test form from `facts.json` and logs step events | PLAT | T0, T2, T3, T5 | 13:30 | One full fill reaches the review page with correct values. |
| T5 | Fake CV and `facts.json` with ids and `not_claimed` | DATA | T1 | 13:15 | The file matches the contract. |
| T6 | Screen: step log, browser speech, key bindings (Space, Esc, Enter), question prompt, approval panel | APP | T1 | 14:00 | Typed events appear in the log and are spoken; keys fire handlers. |
| T7 | `ask_user` and `request_approval` tools; pause, resume and cancel wired to the keys | PLAT | T4, T6 | 14:00 | A run stops at a question, resumes with the answer, and Esc cancels it. |
| T8 | Page fingerprint and approval check, with the tamper switch | PLAT, DATA | T7 | 14:30 | Tampering makes `approved` false and the agent asks again, every time. |
| T9 | Verifier session (read-only) and receipt JSON | PLAT | T8 | 14:45 | A separate session returns a receipt that matches the contract. |
| T10 | Receipt table with sources and replay link | APP | T9 | 14:45 | The table renders from the receipt JSON. |
| T11 | QA: three full runs in a row; stress cases (tamper, Esc, unknown question, slow narration) | DATA | T10 | 15:30 | Three clean runs; a written bug list with each bug fixed or cut. |
| T12 | Demo: captions, 60-second script, backup recording | APP, DATA | T10 | 15:30 | A recording of a clean run exists and the script fits 60 seconds. |
| T13 | Submission text and link on `showcase.hcompany.ai/submit` | ORC | T12 | 15:45 | Submitted and the page loads. |
| T14 | Stretch only after 15:30: ElevenLabs voice, speech-to-text, one real public form stopped before submit | PLAT, APP | T11 | 15:30 | Optional. Never at the cost of T11 or T12. |

## Agent roster and repo layout

**Each worker reads this document, then the pages listed for its role, and edits only the paths it owns.** Proposed layout: `server/` (H calls, tools, fingerprint), `web/` (screen), `testform/` (static pages), `contracts/`, `data/`, `docs/`.

| Agent | Reads first | Owns | Must not touch |
| --- | --- | --- | --- |
| ORC (orchestrator) | Everything above, plus H docs items 1 to 5 | `contracts/`, `docs/`, task tracking, submission | Worker code, unless a worker is blocked for 15 minutes |
| PLAT (platform) | H docs items 1 to 7 and 9 | `server/` | `web/`, `testform/` |
| APP (app and screen) | The narration rules and the contracts; H docs item 7 for the event shape | `web/` | `server/` logic, `testform/` |
| DATA (data, test form, QA) | Project description and the contracts; H docs item 5 for the browser | `testform/`, `data/`, QA notes | `server/`, `web/` |

**How agents talk to each other.** Only through the orchestrator and the files in `contracts/`. A worker that needs a change in another worker's area writes a request to the orchestrator, not a direct edit.

## Gates, cut line and when to stop

**The orchestrator checks each gate by running it, not by asking the worker.** A gate that is not met means stop adding features and fix or cut.

| Time | Gate | If it fails |
| --- | --- | --- |
| 13:00 | An H agent opens a URL and returns structured output (T2), and the test form opens locally (T3). | Stop everything else. Fix the hello run. Tell the human and a mentor. |
| 14:00 | The agent fills the test form, narrates, pauses on a key and asks one question mid-run. | Replace waiting custom tools with steering (pause, `send_message`). Tell the human. |
| 14:45 | Approval is tied to the page, a separate verifier returns a receipt, and the screen shows it. **Features freeze.** | Apply the cut line below. No new features. |
| 15:30 | Three clean full runs in a row, backup recording made. | Cut the weakest feature, re-record, then rehearse. |
| 15:45 | Submitted on the showcase page. | Submit what exists, with the recording. |

**Cut line, in this order**

1. ElevenLabs becomes browser speech (or is never added).
2. The separate verifier becomes a self-check plus a screenshot.
3. The page fingerprint becomes "ask again after any page change".
4. The real-form stretch is dropped; only the test form is used.

**Never cut:** narration, the pause and cancel keys, the approval step, the receipt.

**Stop and report to the human when**

- An agent has been blocked for 15 minutes.
- The same H call has failed three times.
- A gate is missed by more than 15 minutes.
- Anyone is about to do something outside the rules below.

## Rules for all agents

**Fake data only, no real submissions, no secrets in chat or git, and say what you did not test.**

- **Data.** Use the fake CV and our own test form. Never enter real personal details. Never submit a real job application or send a real email.
- **Secrets.** The H key lives in `.env` and is never printed, logged, committed or pasted into chat. Commit only `.env.example`.
- **Git.** One branch per agent, small commits, and no "Co-Authored-By" or "Generated by" lines in commit messages or pull request descriptions (the owner does not want extra contributors showing on the repo).
- **Scope.** Edit only the paths you own. Ask the orchestrator for changes elsewhere.
- **Dependencies.** Do not add a large dependency without telling the orchestrator.
- **Honesty.** Say "not tested" for anything you did not run. Never report a gate as met without running it and attaching the evidence.
- **H limits.** The free plan allows 3 concurrent sessions, so use at most 2 (filler and verifier). Extra sessions fail with 429 and are not queued.
- **Competition rules.** Submissions close at 16:00 sharp. Sponsors are not scored. Do not copy code from other projects without reading its licence; ideas are free to reuse.

**Status report format (every report to the orchestrator or human)**

```
STATUS: <task id> <done | blocked | in progress>
EVIDENCE: <file path, run id or replay link>
NOT TESTED: <anything unverified>
NEXT: <one line>
NEED: <what you need from whom, or none>
```

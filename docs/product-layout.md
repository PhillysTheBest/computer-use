# Job application agent: full product layout

Nov 28, 2026

## The product

**Working title: Verified Apply. A job application agent that fills real application forms on screen, claims only what your CV proves, and submits only after you approve the exact screen you heard.**

Pitch in one line: an application agent you can hear, stop and trust.

You give it a CV and a job link. An H agent opens the real form in the cloud browser and fills it field by field, saying each step aloud. It asks you about anything the CV cannot answer, then stops before submit. A second, read-only session re-reads the page and produces a receipt that shows where every answer came from. It is for anyone, and especially for people for whom long forms are a barrier (dyslexia, low vision, keyboard-only use, English as a second language), because everything can be heard and controlled from the keyboard.

Status: nothing is built yet. The winner details below come from their public project pages, which are self-reported.

## What the winning projects built

Five winners are close to this idea. Their common core is a resume turned into structured facts, a browser agent that fills forms, and a human approval before anything is sent.

| Project | Result | How it works | What made it unique |
| --- | --- | --- | --- |
| [Nori](https://devpost.com/software/nori-6y4bu2) | 2nd, Agent Builders Hackathon | Resume becomes a career graph. It searches roles, scores each match, tailors a one-page resume, and fills the real form with Playwright. Seven tools are exposed over MCP and run through Omnara. Stack: Hono on Fly.io, Next.js, Neon Postgres, Exa. Live submit is still in dry-run mode. | Every resume line traces to a fact, and anything unprovable is marked "not claimed". The apply and add-fact tools always need approval. When a search timed out, it said so instead of inventing results. |
| [JobAgent](https://devpost.com/software/applyai-19sjmz) | Winner, Vertical Agent track, REAL Agent Challenge | Claude parses the resume, proposes titles and companies, and drafts a cover letter that waits for approval. The AGI browser agent then submits the form. It also finds networking contacts and runs a Telnyx voice mock interview. Stack: React and Vite, Express. | One flow from resume to submitted application, plus a voice mock interview. |
| [REAL Hackathon Browser Agent](https://devpost.com/software/real-hackathon-browser-agent) | Winner, REAL Agent Challenge | A vision-language agent with a self-reflection loop, plus a separate orchestrator model that plans and keeps multi-step flows coherent. Stack: Python, Qwen3, OpenRouter. | One general agent handled jobs, forms, email, calendar and hotel booking. |
| [Donna](https://github.com/Aaru1801/donna) | Best Use of ElevenLabs, Best Project Built with Wasp | An ElevenLabs agent runs a voice screen and grades it against a rubric. Booking an interview needs the founder's approval. The public repo is a demo site only. | Each score has a play button that replays the moment it is based on, and the demo includes a page that tries to book without approval to show the gate holds. |
| [Internship Hunt](https://devpost.com/software/internship-hunt-w-agno-gemini-and-agentql) | Best use of Agno, Multimodal AI Agents Hackathon | Gemini analyses the resume, AgentQL pulls live job requirements, and it writes tailored cover letters. I did not open this page in full; the detail comes from my dataset. | Live job requirements feed the application. |

Employer-side winners (warmscreen, CodeVoice) are not copied here, because we are on the candidate side.

## Wow factors to take, and what is new in ours

The aim is to take the winners' best trust features and add the one thing none of them covered: the user can hear and stop the agent.

1. **Provenance with "not claimed" (from Nori).** Every answer the agent types links to a line in your CV. If the CV does not prove it, the field is left blank and the agent asks you.
2. **Approval that visibly holds (from Donna).** Show a deliberate attempt to submit without approval being blocked.
3. **Replayable evidence (from Donna).** Each answer in the receipt links to its CV line and to a screenshot of the field being filled.
4. **Approval tied to the screen (from the SuuS winner).** The "yes" is only valid for the exact page and field values you heard. If anything changes, the agent asks again.
5. **Honest failure (from Nori).** If a step fails or a field is unclear, the agent says so aloud and asks, and never guesses.
6. **Cover letter and answers wait for approval (from JobAgent and Nori).** Nothing is sent without a yes.

**What is new in ours**

- **Narration and keyboard control.** Every action is spoken before it happens. Space pauses, Esc cancels, Enter approves. None of the five winners above offers this.
- **A separate verifier.** A second read-only session re-opens the result and checks it against the receipt.
- **A stated user.** People who struggle with long forms. This ties to the CHI 2026 finding that agents fail blind and keyboard-only users far more often (78.3% of tasks completed by default, 41.67% keyboard-only, 28.3% with a magnifier).

Note: Nori's live submit was still in dry-run mode. Ours should stop before submit by default for the same reason, and only really submit if the organisers say it is allowed.

## How it works for the user

The run is one pass with three places where the user can steer: a question, a pause, and the final approval.

1. **Before the demo.** The user uploads a CV. The app turns it into a list of facts (roles, dates, skills, achievements), each with an id. Anything the CV cannot prove is marked "not claimed".
2. **Start.** The user pastes a job link and says or types "apply".
3. **Fill.** An H agent opens the real form in the cloud browser. Before each step it speaks one plain line, for example "Filling job title from CV, line 3". The same line appears in an on-screen log that a screen reader can read.
4. **Ask.** When a field is not in the CV, the agent calls an ask-user tool, pauses, and asks aloud ("Do you have the right to work in the UK?"). The user answers by voice or key. The answer is saved as "told by you" and only added to the facts if the user approves.
5. **Steer.** Space pauses, Esc cancels, and the user can type into any field themselves and hand control back.
6. **Approve.** On the final screen the agent reads a short summary: name, role, how many fields came from the CV, how many from the user, how many were left blank. It asks "Approve?" The approval is tied to a fingerprint of the page address and the field values. If anything changes, it asks again.
7. **Submit or stop.** Enter approves and the agent clicks submit. In the demo it stops here and shows "would submit", unless organisers allow real submissions.
8. **Verify.** A separate read-only session re-opens the review or confirmation page and compares it with what was expected. The app then reads out a receipt and shows a table of each field, its value, its source (CV line or user), whether it was checked, and a replay link.

## How it scores on the official marking scheme

**My estimate is about 77 out of 100, accurate to roughly ±8.** Reliability is the weak point and depends on one rehearsed flow. The weights come from the kickoff deck; the scores are mine and nothing is built yet.

| Criterion | Weight | What earns the points | Est. |
| --- | --: | --- | --: |
| Use of computer use | 25 | The agent operates a real, messy application form on screen, and the audience watches it. | 21 |
| Technical execution and reliability | 25 | One tested flow, a hostile test form plus one real form, a separate verifier, and the replay link as proof. | 15 |
| Usefulness and impact | 20 | Long forms are a real barrier. The CHI 2026 gap (78.3% vs 41.67% vs 28.3%) gives a quotable number, which we must not present as our result. | 17 |
| Originality and innovation | 15 | The job-agent idea is not new (five winners). Narration, keyboard takeover, screen-tied approval and a separate verifier are what make ours different. | 10 |
| UX and user control | 10 | Spoken steps, pause, cancel, approval, and a receipt with sources. | 9 |
| Demo clarity and Q&A | 5 | One 60-second flow with on-screen captions for the audio. | 5 |

Sponsors are not scored, so ElevenLabs is optional. Browser speech is acceptable if time runs short.

## How it is built on the H platform

[embedded content: architecture · 1 app, 2 H sessions, 1 form]

The app talks to the user and starts two separate H sessions: one acts on the form, the other only reads it afterwards.

**H platform pieces we use**

- **Agent:** a saved agent on `h/web-surfer-pro` (try `h/web-surfer-flash` once for speed) in the `h/browser` environment, visual mode.
- **Skill:** one Markdown skill, narrate-and-gate, created with `POST /skills` and attached to the agent by name. It tells the agent to say its intent before each step and stop before submit or pay.
- **Custom tools:** ask-user and request-approval, which call our app and wait for the user.
- **Steering and events:** stream or `/changes` long-poll for step events; pause, resume, `send_message` and cancel for the keys.
- **Structured output:** the receipt, from the verifier session.
- **Replay:** the Agent View link goes into the receipt.

**Left out on purpose:** subagents (preview, cannot ask the user questions, and the free plan allows 3 concurrent sessions) and desktop mode (no vault, no replay expected).

Not yet confirmed: that a custom tool can hold a run for approval with this agent. Test that first; the fallback is steering.

## What we can reuse from the winners

**Copy their ideas freely. Copy their code only after reading its licence, and ask a mentor whether pre-existing code is allowed.** I have not seen the hackathon rules on reusing code.

| Source | Worth reusing | Licence status | Verdict |
| --- | --- | --- | --- |
| [JobAgent repo](https://github.com/ttokttokttok/job-application) | The resume-parsing prompt, the profile data shape, the approval screens and the dashboard layout. | A `LICENSE` file exists. The README describes it as MIT with a commercial-use restriction, which I could not confirm from the file text. | Read the file first. The browser part uses the AGI API, so it would be replaced with the H agent anyway. |
| [REAL browser agent repo](https://github.com/maxxie114/REAL-Hackathon-browser-agent-benchmark) | Nothing practical. | No licence visible. The README says the orchestrator branch is "kind of broken". | Skip. |
| [Donna demo site](https://github.com/Aaru1801/donna) | The idea of a play button per score and a page that proves the gate holds. | No licence visible; the repo is only a demo site. | Take the idea, not the code. |
| Nori | The career-graph, provenance and "not claimed" design. | No public repo found on its page. | Take the idea only. |
| H's own demo repo (`hcompai/computer-use-agents-demos`) | An official starting point for using the H agents, referenced in H's docs. | Not checked. | Look here first, since it was written for this platform. |

Practical advice: reuse the ideas and write the core fresh. The glue code is small, and a licence problem would cost more than it saves.

## Build plan to 16:00

**Submissions close at 16:00 sharp, so features freeze at 14:45 and the last hour is rehearsal.** Two people: **A** builds the agent, tools and verifier; **B** builds the screen, narration and receipt.

| By | Gate (must be true to continue) | A | B |
| --- | --- | --- | --- |
| 13:00 | An H agent fills one form we host from a CV file, and we receive step events. | Agent config, skill, one session, structured output. | Test form with deliberate traps (mouse-only date picker, unlabelled button), CV facts file. |
| 14:00 | The agent narrates, pauses on a key, and asks one question mid-run. | Ask-user and approval tools, steering calls. | Narration log with speech, key bindings, question prompt. |
| 14:45 | Approval is tied to the page, and a separate verifier returns a receipt. | Page fingerprint check, read-only verifier session. | Receipt table with sources and replay link. **Feature freeze.** |
| 15:30 | Three full runs succeed back to back. | Fix only what breaks. | Captions for the audio, backup recording. |
| 15:45 | Submitted on the showcase page. | Final check of the link and text. | Demo script rehearsed. |

**Cut line, in this order if time runs short:** (1) ElevenLabs becomes browser speech; (2) the separate verifier becomes a self-check plus screenshot; (3) the page fingerprint becomes "ask again after any change"; (4) the real-form stretch is dropped and only the test form is used. **Never cut:** narration, the pause key, the approval step, the receipt.

**Decision at 13:00:** if the agent cannot fill even the test form reliably, stop and tell the mentor. Do not keep adding features.

## The 60-second demo

**Open with the problem, show the agent working with captions on screen, and end on the receipt.**

| Time | What the judges see and hear |
| --- | --- |
| 0-8s | "Long job forms lock people out. Agents are worse for blind and keyboard users: 78% of tasks done normally, 28% with a magnifier." Credit the CHI 2026 paper on screen. |
| 8-20s | Paste a job link and press "apply". The agent opens the real form and speaks: "Filling job title from CV line 3." Captions mirror the audio. |
| 20-30s | The agent stops: "Right to work in the UK? It is not in your CV." The user answers by key. It says "saved as told by you". |
| 30-40s | A judge presses Space. The agent pauses mid-field and resumes. Then the user types one field by hand and hands control back. |
| 40-50s | Final screen: "41 fields: 34 from your CV, 5 from you, 2 left blank. Approve?" Change a value on the page and the approval is cancelled. Approve again. |
| 50-60s | The verifier reads back the confirmation and the receipt table appears with sources and the replay link. Close: "Every answer sourced, every step heard, every result checked." |

**Backup:** a recorded run of the same flow and the Agent View replay link. Say plainly which form is a test form and which is real.

**Likely questions:** why is it different from Nori or JobAgent (answer: narration, keyboard control, screen-tied approval, verifier); does it really submit (answer: stops before submit unless allowed).

## Risks and questions for a mentor

**The biggest risk is a live site that blocks the agent or changes under it, so the demo should lean on a form we control.**

| Risk | Why it matters | What we do |
| --- | --- | --- |
| Real job sites need logins, captchas or bot checks. | The agent cannot pass captchas, and a login needs a vault or profile. | Use our own hostile test form plus one real public form, stopped before submit. |
| Narration lags behind the agent. | The demo feels slow or out of step. | Narrate only on step-intent events and drop stale lines. |
| Custom tools or pausing do not work as assumed with the H agent. | The ask-user and approval steps would break. | Test this before 13:00. If it fails, use steering (pause, `send_message`) instead. |
| Private data in the demo. | A real CV could leak on stage. | Use a fake CV only. |
| Judges see it as a copy of Nori or JobAgent. | Originality is 15% of the score. | Lead with narration, keyboard control and the verifier in the first sentence. |

**Ask a mentor, in this order:**

1. Is a real application submission allowed, or must we stop before submit?
2. Can pre-existing open-source code be used, and must it be declared?
3. Can our concurrency limit be raised from 3 to 10 with our organisation id? (We only need 2 sessions.)
4. How long is the finalist pitch, and is a recorded backup acceptable?
5. How do judges see demos before the 17:15 finalist pitches?

Sources: the five winner project pages and repositories linked above; the H Company docs index at hub.hcompany.ai; the CHI 2026 A11y-CUA paper (arxiv.org/abs/2602.09310).

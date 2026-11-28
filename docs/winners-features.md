# Winning projects: what each does, and every wow factor to build

Source: `data/hackathon_winners_v3.json` (rows marked page-read were read from the project page; CodeVoice is snippet-only; Launch Job Orbit and SmartApply have almost no detail). Everything is self-reported by the projects. Nothing below is tested by us.

## 1. Candidate side (job applications)

### Nori: 2nd place, Agent Builders Hackathon (sponsor: Omnara)
- **Does:** builds a career graph from your resume; searches and scores roles; tailors a one-page resume; fills real application forms with Playwright; stops for approval before submit. Tools are exposed over MCP.
- **Stack:** Next.js, Playwright, MCP, Claude and OpenAI, Exa (search), Neon Postgres with Drizzle. Earlier page read also showed Hono on Fly.io and live submit still in dry-run mode.
- **Wow factors:** every resume line traces to a fact; anything unprovable is marked "not claimed" (an agent that cannot lie about you); apply and add-fact actions always need approval; when a search timed out it said so instead of inventing results.

### JobAgent: winner, Vertical Agent Track, REAL Agent Challenge (sponsors: AGI API, Telnyx AI)
- **Does:** analyses an uploaded resume; finds matching roles; drafts a cover letter that waits for approval; submits the application through browser automation; suggests networking contacts; runs a mock interview with a voice agent.
- **Stack:** React, Vite, Express, Node.js, TypeScript, Anthropic.
- **Wow factors:** one flow from resume to submitted application; a voice mock interview in the same product.

### REAL Hackathon Browser Agent: winner, REAL Agent Challenge
- **Does:** one general vision-language browser agent handles job applications, forms, email, calendar events and hotel bookings across multi-page flows.
- **Stack:** Python, Qwen3, OpenRouter, REAL bench.
- **Wow factors:** an orchestrator model structures tasks and a self-reflection prompt loop keeps multi-step runs coherent; one agent covers varied everyday web tasks.

### Internship Hunt: Best use of Agno, Multimodal AI Agents Hackathon
- **Does:** Gemini analyses the resume; AgentQL scans the web for openings and extracts application requirements; it writes tailored cover letters.
- **Stack:** Python, Streamlit, Gemini, AgentQL, Agno, PyPDF2.
- **Wow factor:** live job requirements feed a personalised application.

### Launch Job Orbit and SmartApply: Global Agent Hackathon (Agno), $150 BrowserUse prize each
Job-hunting and application agents on Agno. The dataset has no further detail, so no features are taken from them.

## 2. Cross-over winner that shaped the approval design
### SuuS: 1st, IceHacks (Best Deployed / Shipped App)
Android voice agent that operates other apps through the Accessibility API, asks aloud when unsure and remembers answers. **Wow factor:** it reads everything back and needs a spoken Submit; approval is tied to the exact screen heard, so a changed screen invalidates it.

## 3. Employer side (not our product, borrowed ideas only)
- **Donna** (Best Use of ElevenLabs; Best Project Built with Wasp): ElevenLabs agent runs a voice screen, grades it against a rubric, proposes interviews only after approval. **Wow:** every score has a play button that replays the exact moment it is based on; booking is gated on human approval. Stack: Wasp, ElevenLabs Agents.
- **warmscreen** (Best Use of Daytona): recruiter agent running voice interviews with proctoring, learning from each one through a seven-agent reflexion loop. The page is thin. Stack: LiveKit, Node, TypeScript.
- **CodeVoice** (winner per repo, snippet-only): ElevenLabs voice interviewer that runs candidate code against hidden tests in a Daytona sandbox and shows a scorecard. **Wow:** the voice agent calls browser client tools that execute code.

## 4. Compiled wow-factor catalogue: what to build in our software
Priority: **P0** must be in the demo today, **P1** if the 14:45 freeze allows, **P2** later or stretch. "Task" = GitHub issue id in the tracker.

| # | Wow factor | Source | How to build it in our software | Pri | Task |
|---|---|---|---|---|---|
| 1 | **Provenance and "not claimed"**: every typed answer links to a CV fact id; unprovable items are never typed | Nori | `facts.json` with ids and a `not_claimed` list; field record has `source`; agent skill forbids typing anything not in facts; unknown fields call `ask_user` | P0 | T4, T5 |
| 2 | **Approval tied to the exact screen**: yes is void if page or values change | SuuS | `request_approval` carries a SHA-256 fingerprint of URL plus sorted field values; tamper switch on the test form proves it | P0 | T8 |
| 3 | **Approval gate visibly holds** (a deliberate attempt to submit without approval is blocked) | Donna | demo step: the tamper switch or a premature submit is refused and the agent asks again | P0 | T8, T12 |
| 4 | **Replayable evidence per answer** | Donna (play button) | receipt row links to the CV fact and to a screenshot or the Agent View replay timestamp of that field being filled | P0/P1 | T9, T10 |
| 5 | **Always-need-approval for risky actions** (apply, add-fact) | Nori | submit and "save new fact" both go through `request_approval` | P0 | T7 |
| 6 | **Honest failure**: say a step failed or timed out instead of inventing | Nori | skill rule plus narration line "I could not find X, asking you"; never guess | P0 | T4, T7 |
| 7 | **Ask aloud when unsure and remember the answer** | SuuS | `ask_user`; answer stored as "told by you", added to facts only if the user approves | P0 | T7 |
| 8 | **Read-back before submit** | SuuS | spoken summary: "41 fields: 34 from CV, 5 from you, 2 blank. Approve?" | P0 | T6, T7 |
| 9 | **One flow resume to application** | JobAgent | CV to facts, job link, fill, approve, verify, all in one screen | P0 | T4 to T10 |
| 10 | **Orchestrator plus self-reflection loop** to keep multi-step runs coherent | REAL Browser Agent | skill tells the agent to re-read the page after each step and compare with the plan; MAIN agent (not the product) plans the build | P1 | T4 |
| 11 | **Narration and keyboard control** (our own addition) | none of the above | spoken intent line per step, on-screen log, Space pause, Esc cancel, Enter approve | P0 | T6, T7 |
| 12 | **Separate verifier session and receipt** (our own addition) | none of the above | second read-only H session re-opens review or confirmation page and returns the receipt as structured output | P0 | T9 |
| 13 | **Live job requirements pulled in** | Internship Hunt | stretch: read requirements from the job page into the facts match (which facts answer which question) | P2 | T14 |
| 14 | **Tailored cover letter that waits for approval** | JobAgent, Internship Hunt | out of scope today; if built, draft goes through `request_approval` | P2 | none |
| 15 | **Voice mock interview** | JobAgent, CodeVoice | out of scope today; ElevenLabs or browser speech reuse from narration | P2 | none |
| 16 | **Role scoring / career graph** | Nori | out of scope today; facts list is the seed of a graph later | P2 | none |
| 17 | **Say when a search or call timed out** | Nori | covered by #6 | P0 | T7 |
| 18 | **Tools exposed over MCP** | Nori | later: expose `fill_form` and `approve` as an MCP server so other agents can call us | P2 | none |

## 5. Differentiation to say out loud (originality is 15%)
Five winners already do job applications. Our first sentence must be: "We are the only one you can **hear and stop**, with approval tied to the screen you heard and a separate verifier that proves the result." Then show the receipt.

## 6. Reuse notes
Take the ideas freely. Code from these projects is reusable only after licence check (see `docs/reference-sources.md` and `docs/reuse-log.md`).

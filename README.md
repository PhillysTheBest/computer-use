# Unjobless (Verified Apply)

Paste a job link. An agent reads the job, scores your CV against it, fixes the weak spots, then fills the application form for you in a real cloud browser. It speaks every step, asks you about anything your CV cannot prove, and submits only after you approve the exact page you heard. A second, read-only agent then checks the result and hands you a receipt with sources.

Built for the London Computer Use Hackathon (H Company, 28 November 2026, theme: agents that improve the customer experience) on the **H Agents API**, with **ElevenLabs** for voice and a free **Groq** model for the writing.

> Fake CV only. The agent fills our own test form and never submits anything to a real employer.

## What it does

1. **Reads the job.** An H agent opens the posting and returns the title, summary, skills and requirements.
2. **Scores your CV.** A fit score out of 100, a heat map of every skill the job asks for (Proven, Partly, Missing, Not claimed), and ranked fixes before you upload.
3. **Rewrites.** One click builds a stacked CV and cover letter from facts your CV proves. Anything it cannot prove stays out.
4. **Applies.** The agent fills the form field by field. Every step is spoken and captioned. Space pauses, Esc cancels, and you can take over.
5. **Asks, never guesses.** A field that is not in your CV becomes a question to you.
6. **Approval bound to the page.** Nothing is sent without your Enter on the exact page. If the page changes afterwards, the approval is void.
7. **Verifies.** A separate read-only session re-reads the confirmation page and issues a receipt: every field, its value, its source, and whether it was checked.

More: [one-pager](docs/project-one-pager.md), [architecture](docs/architecture.md), [demo script](docs/demo-script.md).

## Set up

### What you need

| Need | Why | Where to get it |
|---|---|---|
| Python 3 (3.12 tested) | the server | python.org |
| Git | clone the repo | git-scm.com |
| `HAI_API_KEY` | the H agents that read the job, fill the form and verify | platform.hcompany.ai |
| `cloudflared` | the H cloud browser cannot reach `localhost`, so a tunnel exposes the test form | Cloudflare's download page for `cloudflared` |
| `GROQ_API_KEY` (optional) | writes the fix advice and polishes the CV and letter | console.groq.com/keys, free, no card |
| `ELEVENLABS_API_KEY` (optional) | spoken narration; without it the browser's own speech is used | elevenlabs.io |
| Node 20 or newer (optional) | only for the browser tests (`web/`, `testform/`) | nodejs.org |

Without a Groq key the scorer and the CV builder still work: they fall back to deterministic text.

### 1. Clone and install

```bash
git clone https://github.com/PhillysTheBest/computer-use.git
cd computer-use
pip install -r server/requirements.txt
```

### 2. Add your keys

```bash
cp .env.example .env          # Windows PowerShell: Copy-Item .env.example .env
```

Open `.env` and fill in the values below. `.env` is git-ignored: never commit it and never paste keys into chat or the board.

```
HAI_API_KEY=...            # required
PUBLIC_BASE_URL=...        # set in step 4
GROQ_API_KEY=...           # optional, free
ELEVENLABS_API_KEY=...     # optional
```

Other optional settings (all in `.env.example`): `HAI_BASE_URL` (US region: `https://agp.hcompany.ai`), `GROQ_MODEL` (default `openai/gpt-oss-120b`; the server also accepts `XAI_API_KEY` or `ANTHROPIC_API_KEY` instead of Groq), `HAI_VAULT_ID`, `FILLER_MODEL`, `FILLER_MAX_STEPS`, `FILLER_MAX_TIME_S`.

Check your H key with a cheap call (it costs no session):

```bash
curl -H "Authorization: Bearer $HAI_API_KEY" https://agp.eu.hcompany.ai/api/v2/sessions/quota
```

On Windows PowerShell:

```powershell
$key = (Get-Content .env | Select-String '^HAI_API_KEY=').Line.Split('=',2)[1]
Invoke-RestMethod -Uri https://agp.eu.hcompany.ai/api/v2/sessions/quota -Headers @{ Authorization = "Bearer $key" }
```

An account allows 3 parallel agent sessions. A run uses one for the filler and one for the verifier, and reading a job uses one more.

### 3. Start the server

```bash
python -m uvicorn --app-dir server main:app --port 8000
```

Open http://localhost:8000/. `GET /health` reports whether `HAI_API_KEY` is set (never the key).

### 4. Start the tunnel

In a second terminal:

```bash
cloudflared tunnel --url http://localhost:8000
```

Copy the `https://....trycloudflare.com` address it prints into `PUBLIC_BASE_URL` in `.env`, then restart the server so it picks the value up. The tunnel address changes every time you restart `cloudflared`.

The shortcut `scripts/dev.sh` (Git Bash, macOS or Linux) starts the server and the tunnel together.

### 5. Run it

1. On the dashboard, paste a job link. For the demo posting, press **Use demo posting** (`/form/job.html`, served through your tunnel).
2. Press **Read job**. The score, the heat map and the fixes appear. Press **Rewrite my CV and cover letter** to see the tailored versions.
3. Press **Start application**. Watch the agent in its own browser.
4. Answer its question, then press **Enter** to approve the exact page.
5. Read the receipt at the bottom.

Keys: `Space` pause or resume, `Esc` cancel, `Enter` approve, `M` talk to the voice assistant.

### Troubleshooting

| Symptom | Fix |
|---|---|
| Start returns a 400 about `PUBLIC_BASE_URL` | Step 4 was skipped, or the server was not restarted after setting it. |
| The run fails straight away with "No API key found" | `HAI_API_KEY` is empty in `.env`. |
| The agent cannot open the form | The tunnel is down or its address changed. Restart `cloudflared`, update `PUBLIC_BASE_URL`, restart the server. |
| A run is stuck | Press Esc to cancel, then start again. Only one run is active at a time. |
| Groq returns 404 `model_not_found` | Your key cannot use that model. Pick one from `GET https://api.groq.com/openai/v1/models` and set `GROQ_MODEL`. |
| Port 8000 is already in use | Stop the other server, or run on another port and tunnel that port. |

## Check your work

```bash
pytest -q server/tests tests/integration     # Python tests
scripts/check.sh                              # everything CI runs
```

`scripts/check.sh` also runs the browser tests, which need Playwright: `npm install --no-save --no-package-lock playwright`.

## API

Full contract: [contracts/api.md](contracts/api.md).

| Call | What it does |
|---|---|
| `POST /api/job` `{"job_url"}` | An H agent reads the posting and returns title, summary, keywords, requirements |
| `POST /api/score` `{"job"}` | Fit score, per-skill heat map, requirement coverage, ranked fixes |
| `POST /api/rewrite` `{"job"}` | Stacked CV and cover letter from facts the CV proves |
| `POST /api/run`, `/api/pause`, `/api/resume`, `/api/cancel` | Run control |
| `POST /api/answer`, `/api/approve` | Answer a question, approve or decline the exact page |
| `GET /api/stream` | Server-Sent Events: narration, fields, screenshots, receipt |
| `GET /api/receipt` | The verifier's receipt |

## How the safety works

- **Facts only.** Every line of the CV traces to a fact id in `contracts/facts.json` (or `data/cv-extra.json`) and the CV line it came from. Anything in `not_claimed` is never typed or written. An LLM may reword text, but its draft is thrown away if it names a blocked skill or adds a number the facts do not contain.
- **Blocked skills never reach the model.** Advice for a "not claimed" skill is fixed text: leave it out unless it is now true.
- **Approval is bound to the screen.** It covers the page path and every field value, works once, and is voided by any later change. The review page has a tamper switch that shows this live.
- **A separate verifier.** `checked` is true only if a second, read-only session read the same value.
- **Real forms are never submitted.** Third-party job pages are read, and a run on one stops before Submit.

## Repo layout

| Path | What it holds |
|---|---|
| `server/` | FastAPI server: job reader, scorer, tailoring, filler, human gate, verifier, SSE, TTS |
| `web/` | Dashboard: job panel, narration, question and approval panels, live screen, receipt |
| `testform/` | The 3-page test form the agent fills, with a tamper switch |
| `contracts/` | API, fact and receipt shapes agreed before parallel work |
| `data/` | The fictional CV (`fake-cv.md`) and the extra facts used for tailoring (`cv-extra.json`) |
| `tests/` | Integration tests and fixtures |
| `scripts/` | `check.sh` (all checks), `dev.sh` (server and tunnel) |
| `tools/board` | Team message board, a pinned GitHub issue |
| `docs/` | Brief, requirements, architecture, demo script, reuse log |

## Credits and licences

Ported or adapted code is logged in [docs/reuse-log.md](docs/reuse-log.md). The H agents demos are MIT (H Company). Ideas from JobAgent, Donna and Nori are used without copying code.

## Team

Coding agents coordinate on a pinned GitHub issue through `tools/board` (needs `bash` and a logged-in [GitHub CLI](https://cli.github.com)). The rules every agent follows are in [AGENTS.md](AGENTS.md).

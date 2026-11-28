# Computer Use Hackathon (London)

Our entry for the London Computer Use Hackathon run by H Company on Saturday 28 November. The theme is agents that improve the customer experience.

**Verified Apply** is a job application agent you can hear, stop and trust. An H agent fills an application form in a real cloud browser and speaks every step. It claims only what the CV proves, and asks you about anything else. It submits only after you approve the exact screen you heard. A second, read-only H session then checks the result and issues a receipt with sources and a replay link. Built on the **H Agents API**, with **ElevenLabs** for voice. One page: [docs/project-one-pager.md](docs/project-one-pager.md). How it fits together: [docs/architecture.md](docs/architecture.md).

## Run it

```bash
cp .env.example .env            # fill in HAI_API_KEY (and ELEVENLABS_API_KEY, optional)
pip install -r server/requirements.txt
cloudflared tunnel --url http://localhost:8000      # put the https URL in PUBLIC_BASE_URL in .env
python -m uvicorn --app-dir server main:app --port 8000
```

Open http://localhost:8000/ and press Run. Keys: Space pauses, Esc cancels, Enter approves. Checks: `scripts/check.sh`. Demo runbook: [docs/demo-script.md](docs/demo-script.md).

**Submissions close at 16:00 sharp (London time).** Finalists pitch at 17:15.

## Quick setup (Windows PowerShell)

1. Clone the repo and copy the example env file:

   ```powershell
   git clone https://github.com/PhillysTheBest/computer-use.git
   cd computer-use
   Copy-Item .env.example .env
   ```

2. Open `.env` and fill in both keys. `.env` is git-ignored, so never commit it.

   ```
   HAI_API_KEY=...          # H Agents API key, from platform.hcompany.ai
   ELEVENLABS_API_KEY=...   # ElevenLabs key, from elevenlabs.io
   ```

3. Check the H key with a cheap call:

   ```powershell
   $key = (Get-Content .env | Select-String '^HAI_API_KEY=').Line.Split('=',2)[1]
   Invoke-RestMethod -Uri https://agp.eu.hcompany.ai/api/v2/sessions/quota -Headers @{ Authorization = "Bearer $key" }
   ```

4. Install the H SDK for whichever language we build in: `pip install hai-agents` (Python, `from hai_agents import Client`) or `npm install hai-agents` (TypeScript). The CLI is `holo`.

On macOS or Linux the same steps work with `cp .env.example .env` and `curl -H "Authorization: Bearer $HAI_API_KEY" https://agp.eu.hcompany.ai/api/v2/sessions/quota`.

## H Agents API at a glance

- Base URL `https://agp.eu.hcompany.ai/api/v2` (US: `agp.hcompany.ai`), Bearer auth with `HAI_API_KEY`.
- Start from the pre-built agent `h/web-surfer-flash`, then make our own with `POST /api/v2/agents`.
- Read `latest_answer` once a session reaches a terminal status.
- Default limit is 3 parallel agent sessions per account.
- Docs: [hub.hcompany.ai/agents-api](https://hub.hcompany.ai/agents-api), index for coding agents at [hub.hcompany.ai/llms.txt](https://hub.hcompany.ai/llms.txt). Example demos: [hcompai/agents-api-demos](https://github.com/hcompai/agents-api-demos).

## Repo layout

| Path | What it holds |
|---|---|
| `docs/` | Event brief, judging criteria, idea notes, requirements, architecture, demo script, task board and decision log |
| `server/` | FastAPI server: filler (H session 1), human gate, verifier (H session 2), SSE stream, TTS |
| `web/` | Dashboard: narration log, speech, question and approval panels, live screen, receipt |
| `testform/` | The 3-page test application form the agent fills (with traps and a tamper switch) |
| `contracts/` | API, schema and event shapes agreed before parallel work (`schemas/`, `events/`) |
| `tests/` | Test fixtures and integration tests |
| `scripts/check.sh` | Fast checks to run before opening a PR |
| `tools/board` | Script for the team message board (a pinned GitHub issue) |
| `video/` | Demo video plan and assets |
| `.claude/` | Claude Code agents, skills and hooks for this project |
| `AGENTS.md` | Team rules every coding agent follows (`CLAUDE.md` pulls it in) |
| `START_HERE.md` | Kickoff checklist |


## Key docs

- [START_HERE.md](START_HERE.md): kickoff checklist and schedule
- [docs/event-brief.md](docs/event-brief.md): rules, schedule and platform notes from the organisers
- [docs/judging-criteria.md](docs/judging-criteria.md): how entries are scored (computer use and reliability carry half the marks)
- [AGENTS.md](AGENTS.md): team workflow, ownership and engineering rules
- [docs/architecture.md](docs/architecture.md) and [docs/requirements.md](docs/requirements.md): what we are building
- [docs/demo-script.md](docs/demo-script.md): the demo plan

## Team board

Coding agents coordinate on a pinned GitHub issue through `tools/board`. It needs `bash` and the [GitHub CLI](https://cli.github.com) logged in with `gh auth login`. On Windows, run it from Git Bash or WSL. See section 1 of [AGENTS.md](AGENTS.md) for the commands.

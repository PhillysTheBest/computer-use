# Event brief: The Computer Use Hackathon (London)

Source: organiser kickoff deck "London Hackathon Intro". Official wording is in the deck; this is a faithful extract.

**Theme:** One day, one question: how can agents improve the customer experience? "Make customers' lives easier. Ship it in a day."

## Rules
- Teams of 1 to 4 builders. About 80 builders in total.
- Build on the **H Agents API** to fix a customer frustration.
- **Submissions close at 16:00 sharp** on Saturday 28 Nov (London time).
- Prizes: £1,500 / £750 / £500, plus £250 for the best X post.
- Hands-on help from H Company researchers and engineers (mentors on site, also for Cognee and incident.io).

## Schedule (Sat 28 Nov, London time)
| Time | Event |
|---|---|
| 09:30 | Opening ceremony |
| 10:00 | Hacking starts |
| 12:00 | Lunch |
| 16:00 | Snacks, submissions close, judging begins |
| 17:00 | Finalists announced |
| 17:15 | Finalists pitch on stage |
| 17:45 | Jury deliberation |
| 18:00 | Winners and closing |

Plan backwards from 16:00: working end-to-end slice early, feature freeze well before submission, demo rehearsed for a stage pitch.

## Platform: H Agents API (use this, not the Models API)
- **Agents API** = the full agent. Hand off a task and an agent does it in a real browser or on a desktop. Start from a pre-built agent or create your own. Watch it live and redirect it mid-run. SDKs: Python, TypeScript, CLI, cURL.
- **Models API** = the Holo models only; you would build the whole agent loop yourself. Too much for one day.
- HoloTab (no-code Chrome extension) is not needed today.
- Getting started: (1) redeem the code for credits on platform.hcompany.ai (Billing and Subscription); (2) read the docs at hub.hcompany.ai/agents-api (give them to coding agents); (3) create an API key at platform.hcompany.ai; (4) create a computer-use agent in the platform UI or via the Agents API (`POST /api/v2/agents`).
- **API facts (from the H docs):** base URL `https://agp.eu.hcompany.ai/api/v2` (US: `agp.hcompany.ai`), Bearer auth with the key in `HAI_API_KEY`. SDK: `pip install hai-agents` (`from hai_agents import Client`) or `npm install hai-agents`; CLI: `holo`. Quick pre-built agent: `h/web-surfer-flash`. Read `latest_answer` once a session reaches a terminal status. Cheap key test: `GET /sessions/quota`. Docs index: https://hub.hcompany.ai/llms.txt. Note: the Claude cloud environment blocks hcompany.ai hosts, so test calls must run from a machine with open network access.
- Platform UI shows sessions and status, agents, skills, environments, browser profiles, vaults, schedules, API keys, webhooks, billing.
- **Workstation (early access preview):** a cloud computer with apps and a terminal; the agent can click and run code, install apps and return files. Parallel sessions, laptop can be closed. No vault or proxy yet; for logins and stealth run the agent on your own machine with Desktop. Docs: hub.hcompany.ai/agents-api/workstation.
- Demos to fork: github.com/hcompai/agents-api-demos. Showcase of 60+ agents (submit yours there): showcase.hcompany.ai.

## Tips from the organisers
1. Use computer use where it adds the most: apps with no API, or alongside APIs. Holo4 clicks through interfaces, runs code and calls tools.
2. Give the agent custom tools that call your own code (ask the user before paying, look up an order, hand off to a human).
3. Each account runs 3 parallel sessions by default; ask an H mentor or Discord with your org ID to raise it to 10 or more.
4. Low on credits? Ask.

## Partners (optional integrations; check each works and has a fallback)
- **ElevenLabs:** realistic voices and text-to-speech in dozens of languages. Every participant gets 1 month of Creator free; winners get Pro or Scale.
- **AWS:** cloud infrastructure to deploy and scale.
- **Zendesk:** customer service AI agents and Copilot; startups can claim up to $25k in free Zendesk.
- **Cognee:** open-source memory platform for agents (persistent knowledge). Contributing to the prize pool; mentors on site.
- **incident.io:** AI software reliability platform (On-Call, Investigations, Incident Response, Nexus). Contributing to the prize pool; mentors on site.

## Open questions for organisers
- Exact submission format and portal (not stated in the deck).
- Whether partner tracks have separate prizes or criteria.
- How the X post is judged and where to post it.

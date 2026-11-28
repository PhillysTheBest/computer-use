# Demo script

This is the operator runbook. The pitch wording and the submission text live in `docs/submission.md` (T12/T13). A full live run takes about 3 minutes (filler about 2 min, plus the human's question and approval, plus the verifier, capped at 90 s). So the 60-second judge view is the recorded run, cut at the beats below, and the live run is optional.

## Before the demo (T-10 min)
1. `.env` has `HAI_API_KEY` and `PUBLIC_BASE_URL`, plus `ELEVENLABS_API_KEY` for the better voice.
2. Start the server with `python -m uvicorn --app-dir server main:app --port 8000` and the tunnel with `cloudflared tunnel --url http://localhost:8000`. Put the tunnel URL in `PUBLIC_BASE_URL` and restart the server. (Or use the one-command script from PR #38 once it is merged.)
3. Check the H quota: `curl -H "Authorization: Bearer $HAI_API_KEY" https://agp.eu.hcompany.ai/api/v2/sessions/quota`. At least 2 sessions must be free (filler, then verifier).
4. Open `http://localhost:8000/` and confirm the dashboard shows `idle`. Open the backup video and the replay link in other tabs.

## The 60-second judge view
| Time | On screen | What the judge hears or sees | Proves (judging criterion) |
|---|---|---|---|
| 0-8 s | Dashboard, press Run | "Opening the application form." The live agent screen appears | computer use on a real browser (25%) |
| 8-20 s | Agent fills fields; log lines with fact ids | one spoken line per step; the pointer-only date picker gets done | technical execution (25%), UX (10%) |
| 20-26 s | Press Space, then Space again | the narration stops, the state shows `paused`, then it resumes | user control (10%) |
| 26-34 s | Question panel: "Do you have the right to work in the UK?" | the agent waits; answer by keyboard | honest: asks rather than guesses (20%) |
| 34-44 s | Review page, approval panel: "8 fields: 6 from CV, 1 from you, 1 blank. Approve?" | flip the tamper switch, and the approval is refused with "page changed"; the agent asks again | approval tied to the exact screen (originality, 15%) |
| 44-50 s | Press Enter to approve, then the confirmation with VA-XXXXXX | submit allowed only now | reliability (25%) |
| 50-60 s | Receipt table: field, value, source (`f4 · cv:line 6`, `Told by you`, `Kubernetes not claimed`), Verified | a second read-only session checked every value; replay link | verification (25%), demo (5%) |

## Fallbacks
- **H slow or down, or quota full:** play the backup recording from `video/`, then open the public replay link (e.g. https://agp.eu.hcompany.ai/share/api/v1/trajectories/99bf3d0a-d939-4fa9-ae59-532b2ad9a7c1).
- **Tunnel dies:** restart cloudflared, update `PUBLIC_BASE_URL`, restart the server, and press Run again.
- **The agent gets stuck:** press Esc (state `cancelled`), then Run again. Each run starts with a clean gate.
- **No ElevenLabs key:** browser speech is used automatically.

## Evidence to show if asked
- Tests: `scripts/check.sh` (pytest for server, gate, verifier and fingerprint; node tests for web and testform; schema checks).
- Live runs: VA-PSYSVV with 8/8 checked (filler 99bf3d0a, verifier 66999738); three in a row VA-OK16HN, VA-8BHLU0, VA-GDSRGJ; tamper refused (session 49d5c630).
- Honest limits: the test form is ours; a real public form is a stretch and is always stopped before submit; the accessibility figures come from the A11y-CUA paper, not from our own testing.

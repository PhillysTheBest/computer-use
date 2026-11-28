# Demo script

## Before going on stage (5 min)
1. `HAI_API_KEY` in `.env`; `GET /sessions/quota` shows at least 2 free slots.
2. Start the server and the tunnel; open the dashboard at `$PUBLIC_BASE_URL/`.
3. One warm-up run to the receipt, then reload the dashboard.
4. Have open in tabs: the backup recording, and the replay link of the last clean run.

## The 60-second judge view
| Time | Do | Say / they see |
|---|---|---|
| 0-8 s | Dashboard on screen. | "Long job forms lock people out. Agents make it worse for blind and keyboard users: 78% of tasks done by default, 28% with a magnifier (CHI 2026, A11y-CUA)." |
| 8-20 s | Press Run. | The live cloud browser opens our test form. Each step is spoken and captioned: "Filling full name from CV line 1." |
| 20-30 s | Wait for the question. | "Right to work in the UK? It is not in your CV." Answer by keyboard. The log shows it saved as told by you. |
| 30-38 s | Press Space, then Space again. | The agent pauses mid-form (no narration) and resumes. |
| 38-50 s | At the approval panel, flip the tamper switch, then press Enter. | "8 fields: ... Approve?" The page changed, so the approval is cancelled and the agent asks again. Turn tamper off, press Enter. |
| 50-60 s | Wait for the receipt. | A second, read-only session reads the confirmation back. Receipt: every field, its source, checked, and the replay link. "Every answer sourced, every step heard, every result checked." |

## If live services fail
- Tunnel or H down: play the backup recording; open the public replay link (no login needed).
- Run stuck: Esc cancels the session; start a new run (one active run at a time).
- No ElevenLabs key: browser speech reads the same lines.

## Evidence to show if asked
- Replay of a full run: https://agp.eu.hcompany.ai/share/api/v1/trajectories/99bf3d0a-d939-4fa9-ae59-532b2ad9a7c1
- Three clean runs in a row (VA-OK16HN, VA-8BHLU0, VA-GDSRGJ, 8/8 checked each) and a tamper pass.
- `pytest server/tests` and `scripts/check.sh` on the submitted commit.

## Likely questions
- **How is this different from Nori or JobAgent?** Spoken, captioned steps; keyboard pause, cancel and answers; approval bound to the exact page; a separate verifier and receipt.
- **Does it really submit?** Only our test form, only after an approval that still matches the page. Real forms are stopped before Submit. Fake CV only.
- **What if the agent misreads a value?** The verifier reads the page independently; a mismatch shows as Unverified with what it saw.

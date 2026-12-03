# Deploying to Vercel

Files: `index.py` (root entry, Vercel's FastAPI zero-config: no rewrites needed), `vercel.json` (300 s max), `requirements.txt` (runtime deps inline, Vercel cannot parse `-r`). Live: https://verified-apply.vercel.app (team groundtruth-app). Deploy from a clean export of main so no local-only files go up.

## Environment variables to put in Vercel (Project, Settings, Environment Variables)
| Name | Value | Notes |
|---|---|---|
| `HAI_API_KEY` | your H key | Secret. Never commit it. |
| `PUBLIC_BASE_URL` | the deployment URL, e.g. `https://your-app.vercel.app` | The H cloud browser opens `$PUBLIC_BASE_URL/form/index.html`. Set it after the first deploy, then redeploy. |
| `ELEVENLABS_API_KEY` | optional | Voice. Without it the browser speaks. |
| `XAI_API_KEY` or `GROQ_API_KEY` or `ANTHROPIC_API_KEY` | optional | Writing only (CV and cover letter). Without one the plain template is used. |
| `HAI_VAULT_ID` | optional | An H vault you filled in yourself. |

Do NOT set `FACTS_FILE` or upload a real CV to a public deployment: anyone with the URL can call `/api/run`.

## Deploy
```bash
npm i -g vercel
vercel login
vercel link
vercel env add HAI_API_KEY
vercel --prod
```

## Limits (be honest in the demo)
- Vercel functions freeze after a response and do not share memory, so the background run thread, the in-memory run state and the SSE stream can drop mid-run. The dashboard, test form and `/api/tts` work; a full live run is only reliable locally (`uvicorn` plus a tunnel) or on a long-lived host.
- A public URL lets anyone start a run on your H quota. Protect it (Vercel password protection) before sharing.

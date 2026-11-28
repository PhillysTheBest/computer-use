# Integration log

Date/time, what was merged, smoke-test result, what broke, who fixes it. All times are London on 28 Nov 2026 (GitHub merge time). Test counts are the ones posted on the board (issue #7) at merge time.

| Time | Merged | Smoke / test result | What broke or was found | Fixed by |
|---|---|---|---|---|
| 12:51-12:57 | #24 test form, fake CV, dashboard; #25 receipt table; #27 tamper feedback | node tests for web and testform | none | P4 |
| 13:13-13:15 | #6 hello run (T2); #28 verifier and receipt | hello run live; verifier unit tests | none | P1, P3 |
| 13:27-13:28 | #29 human gate; #30 server shell, SSE, filler | pytest 29 passed, check.sh passed, gate routes mounted | review: two events modules, reset left tools blocked, MIT notice missing | P2 in #31 |
| 13:32 | #32 verifier value checks, public replay link | pytest 35 passed | live verifier not yet tested | P3 |
| 13:53 | #33 receipt `submitted` from the stored reference; #34 `/web` mount and `.mjs` MIME | pytest 42 passed, check.sh passed | `/web/*` 404 and `.mjs` served as text (found in #34) | P1 |
| 13:59-14:00 | #31 gate review fixes; #35 live screen and ElevenLabs | pytest 55 passed; ElevenLabs `/api/tts` gave audio/mpeg in 1.5 s | #35 merged while blocked, and it conflicted with #36 in filler.py | P1 merged main into #36 |
| 14:04 | #36 filler calls ask_user, keeps the submitting state | pytest 61 passed; LIVE PASS filler 99bf3d0a and verifier 66999738: VA-PSYSVV, 8/8 checked, 175 s | the filler had never called ask_user before #36 | P1 |
| 14:13 | #37 gate call ids unique across reset | pytest 61-62 passed | the web UI hid run 2's question after a timed-out question in run 1 | P2 |
| 14:14-14:18 | (QA, #19) isolated build #31 + #36 | 3 runs in a row VA-OK16HN, VA-8BHLU0, VA-GDSRGJ, 8/8 each; tamper refused (49d5c630) | Esc right after start: H session d7ce4b83 kept running to step 13 | P1 in #54 |
| 14:32-14:33 | #40 approval panel shows the page's values; #39 verifier session interrupted on cancel; #44 submission draft, architecture, demo script; #45 reuse log ideas | pytest 66 passed, check.sh passed | #41 and #43 conflicted with #40 and #39 (appended tests only) | P2/P3: main merged in, 70 and 68 passed |
| 14:36 | #57 J1 + J2 job reader and tailoring | see #57 | pivot work, not part of the test-form flow | J1/J2 owner |

Open at the time of writing: #41 (real form stops at approval), #43 (receipt provenance), #54 (early cancel), #55 (docs), #38 (one-command demo script).

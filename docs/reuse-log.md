# Reuse log

Every reference repo is cloned into `reference/` (gitignored). Read its licence before porting. Add a row for each thing actually copied.

## Licences checked (2026-11-28)
| Repo | Licence (read from file) | Decision |
|---|---|---|
| hcompai/computer-use-agents-demos | MIT, `LICENSE.txt`, (c) 2026 H Company | code may be ported; keep the MIT notice in ported files |
| ttokttokttok/job-application (JobAgent) | `LICENSE`: "MIT License with Commercial Use Restriction", non-commercial only without written permission | ideas only, no code |
| Aaru1801/donna | no licence file | ideas only, no code |
| Nori | no public repo | ideas only |
| maxxie114/REAL-Hackathon-browser-agent-benchmark | not cloned, no licence seen | skip |

## Lead decision (2026-11-28, TYK3, said in chat)
TYK3 states JobAgent and Donna may be taken and adapted as open projects. Not independently verified: JobAgent's `LICENSE` still reads "MIT with Commercial Use Restriction" and Donna has no licence file. Use is limited to this non-commercial hackathon build, and anything taken must be listed below and declared in the submission. Nori has no public code. Anything ported is adapted into our owned paths, never edited inside `reference/`.

## Code ported
| Date | From (repo, file, function) | Into (our file) | Who |
|---|---|---|---|
| 2026-11-28 | hcompai/computer-use-agents-demos `examples/qa/shared.py` `build_reviewer_agent()` / `ReviewResult` | `server/verifier.py` (PR #28) | Young's Codex |
| 2026-11-28 | hcompai/computer-use-agents-demos `examples/_shared.py` `browser_env()` | `server/verifier.py` (PR #28) | Young's Codex |
| 2026-11-28 | hcompai/computer-use-agents-demos `examples/extract_anything/functions/_common.py` `run_extraction()` / `parse_answer()` | `server/verifier.py` (PR #28) | Young's Codex |
| 2026-11-28 | hcompai/computer-use-agents-demos `examples/_shared.py` `browser_env()`, `_event_tailer()` (long-poll loop), `_extract_body()` (idea) | `server/filler.py` (P1) | TYK3's Claude Code |
| 2026-11-28 | hcompai/computer-use-agents-demos `examples/counterfeit_detection/main.py` `_run_watched()` (TransportError retry), `tooled()` (inline Agent with tools) | `server/filler.py` (P1) | TYK3's Claude Code |
| 2026-11-28 | hcompai/computer-use-agents-demos `examples/qa/shared.py` `_parse_skill_file()` | `server/filler.py` `load_skill()` (P1) | TYK3's Claude Code |
| 2026-11-28 | hcompai/computer-use-agents-demos `examples/counterfeit_detection/local_tools.py` `build_record_tool()` (`@tool` local-tool pattern, docstring-as-instructions) | `server/gate.py` `build_gate_tools()` (PR for #16) | Philbert's Claude Code |

Declare everything ported here in the submission text as well.

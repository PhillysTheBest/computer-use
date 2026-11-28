# Reference sources: datasets, projects and code to reuse

Read this before copying anything. Ideas are free to reuse. Code is reused only after the licence is read and logged in `docs/reuse-log.md`. The hackathon rules on pre-existing code are unconfirmed (mentor question 2 in `docs/orchestrator-handoff.md`), so declare anything reused in the submission.

## 1. Datasets (already in this repo)
- `data/hackathon_winners_v3.json`: 181 past hackathon winners. Fields: name, hackathon, placement, what_it_does, wow_factor, tags, tech, sponsors, project_url, confidence. Tags were assigned by hand and 11 rows are snippet-only, so treat them as indicative. Query it read-only, for example:
  `python3 -I -c "import json;d=json.load(open('data/hackathon_winners_v3.json'));print([r['name'] for r in d if 'job' in ' '.join(r.get('tags',[]))])"`
- `docs/product-layout.md` has the five job-agent winners summarised (Nori, JobAgent, REAL Browser Agent, Donna, Internship Hunt). `project_url` in the dataset points to each project page.

## 2. Where to download code (clone OUTSIDE the tracked tree)
Clone into `reference/` (gitignored, never committed) so third-party code cannot leak into our repo by accident:

```
mkdir -p reference && cd reference
git clone --depth 1 https://github.com/hcompai/computer-use-agents-demos      # H official demos. Look here FIRST
git clone --depth 1 https://github.com/ttokttokttok/job-application            # JobAgent
git clone --depth 1 https://github.com/maxxie114/REAL-Hackathon-browser-agent-benchmark   # skip: no licence seen, orchestrator branch broken
git clone --depth 1 https://github.com/Aaru1801/donna                          # demo site only, take the idea not the code
```
Nori has no public repo (page: https://devpost.com/software/nori-6y4bu2). Other project pages are in `docs/product-layout.md`.
If a clone is blocked (cloud sandbox allowlists, or the private repo needs access), tell the human; do not look for mirrors.

## 3. Licence check (required before porting any code)
For each repo: read `LICENSE` and the README licence line, then add a row to `docs/reuse-log.md`: repo, licence, what you took, which file of ours it went into, date. Licence status so far:
| Repo | Status |
|---|---|
| hcompai/computer-use-agents-demos | not checked; written for this platform, best starting point |
| ttokttokttok/job-application (JobAgent) | LICENSE file exists; README says MIT with a commercial-use restriction, unconfirmed. Read it |
| maxxie114/REAL-Hackathon-browser-agent-benchmark | none visible; skip |
| Aaru1801/donna | none visible; idea only |
If the licence is unclear or restrictive, do not port the code: take the idea and write it fresh.

## 4. What to take and where it goes in OUR repo
| Take | From | Goes into | Owner |
|---|---|---|---|
| Official H SDK usage patterns (client, sessions, skills, custom tools, steering) | H demos repo, `hai-agents` skill | `server/` | BUILDER-1 |
| Resume-parsing prompt and profile data shape (re-write, adapt to facts.json) | JobAgent | `data/`, `contracts/facts.json` (MAIN approves shape) | BUILDER-2 / MAIN |
| Approval screens and dashboard layout (ideas) | JobAgent | `web/` | BUILDER-2 |
| Play-button-per-score and "gate visibly holds" demo page (idea) | Donna | `web/`, `testform/` | BUILDER-2 |
| "not claimed" provenance design (idea) | Nori | `contracts/`, `server/` | MAIN / BUILDER-1 |
Edit copied code in our own files under our owned paths, never inside `reference/`. Replace any AGI or other browser-agent calls with the H agent. Keep copied files' original licence header.

## 5. Install the official H coding skill
Install the `hai-agents` skill so your agent writes correct SDK code: https://hub.hcompany.ai/computer-use-agents/coding-skills (repo path `skills/hai-agents` in `hcompai/computer-use-agents-demos`). `pip install "hai-agents[cli]"` gives the SDK and `holo` CLI.

## 6. Docs to read
H docs index https://hub.hcompany.ai/llms.txt; quickstart https://hub.hcompany.ai/computer-use-agents/quickstart; API reference https://agp.hcompany.ai/share/docs. Full list in `docs/orchestrator-handoff.md` ("Read first").

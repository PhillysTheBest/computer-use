# Verified Apply: where everything is

Read in this order:

1. `docs/project-one-pager.md`: what we are building, in one page.
2. `docs/product-layout.md`: full product description, the winners it borrows from, marking-scheme fit, H platform design, build plan, demo script, risks.
3. `docs/orchestrator-handoff.md`: reading list for the H docs, start-off prompt, contracts, task line-up T0 to T14, roster, gates, cut line, rules.
4. `data/hackathon_winners_v3.json`: 181 past hackathon winners (name, hackathon, placement, what_it_does, wow_factor, tags, tech, sponsors, project_url, confidence). Tags were assigned by hand and 11 rows are snippet-only, so treat them as indicative.

Both long docs are Markdown exports of Claude Docs artifacts:
- Product layout: https://claude.ai/artifact/1aoDLe6Cht3KG1DVqN14ct
- Orchestrator handoff: https://claude.ai/artifact/Mr3ayHFoV4377zsRkDTG7s

Open items: the architecture diagram in the product layout is not in the Markdown copy (see the artifact). Since verified live: H local tools hold a run while the user answers (`ask_user` and `request_approval` in `server/gate.py`; live run 99bf3d0a), and the per-step event format is handled in `server/filler.py` (see `server/h-notes.md`).

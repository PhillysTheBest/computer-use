"""Score a CV against one job posting and say where it is weak.

score(facts, job) -> {overall, categories[], heatmap[], weaknesses[], used_llm}
POST /api/score    {"job": JobInfo}            (default: the job last read by /api/job)
POST /api/rewrite  {"job": JobInfo, "focus": []} -> tailored CV + cover letter (server/tailor.py)

The score is deterministic and explainable: every cell of the heat map is tied to fact ids.
An optional LLM only writes the advice text; it never changes a number and its text is
discarded if it mentions anything in facts["not_claimed"]. A keyword the CV cannot prove is a
weakness, never something to write in: the advice says "add it only if true".
"""
import re

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

try:
    import llm as _llm
    import tailor as _tailor
except ImportError:  # imported as server.scorer
    from server import llm as _llm
    from server import tailor as _tailor

router = APIRouter()

WEIGHTS = {"keywords": 0.5, "requirements": 0.3, "evidence": 0.2}
_NUMBER = re.compile(r"\d")


def _fact_text(facts):
    return " ".join(f.get("text", "") for f in facts["facts"])


def _blocked(facts, term):
    return any(_tailor._has_term(term, n) or _tailor._has_term(n, term) for n in facts.get("not_claimed", []))


def _tokens(s):
    return [t for t in _tailor._norm(s).split() if len(t) > 2]


def keyword_row(facts, kw, in_requirements):
    ids = [f["id"] for f in facts["facts"] if _tailor._has_term(f.get("text", ""), kw)]
    if _blocked(facts, kw):
        strength, state = 0.0, "not_claimed"
        ids = []
    elif ids:
        strength, state = 1.0, "proven"
    else:
        # Partial credit only when most words of a multi-word keyword appear in the CV.
        toks = _tokens(kw)
        have = sum(1 for t in toks if _tailor._has_term(_fact_text(facts), t))
        strength = round(0.5 * have / len(toks), 2) if len(toks) > 1 and have else 0.0
        state = "partial" if strength else "missing"
    return {"keyword": kw, "importance": 2 if in_requirements else 1, "strength": strength,
            "state": state, "fact_ids": ids}


def requirement_row(req, rows_by_kw):
    hits = [r for kw, r in rows_by_kw.items() if _tailor._has_term(req, kw)]
    if not hits:
        return {"requirement": req, "strength": None, "keywords": []}  # nothing checkable: not scored
    strength = round(sum(r["strength"] for r in hits) / len(hits), 2)
    return {"requirement": req, "strength": strength, "keywords": [r["keyword"] for r in hits]}


def evidence_quality(facts):
    """Share of roles backed by a measured achievement (the Y in Google's XYZ). No roles scores 0."""
    roles = [f for f in facts["facts"] if f.get("kind") == "role"]
    if not roles:
        return 0.0, []
    def measured(role):
        own = [role] + [f for f in facts["facts"] if f.get("kind") == "achievement" and f.get("of") == role["id"]]
        return any(_NUMBER.search(re.sub(r"(19|20)\d\d", "", f.get("text", ""))) for f in own[1:] or own[:0])
    gaps = [r["id"] for r in roles if not measured(r)]
    return round(1 - len(gaps) / len(roles), 2), gaps


def _weighted(rows):
    total = sum(r["importance"] for r in rows)
    return sum(r["importance"] * r["strength"] for r in rows) / total if total else 0.0


def _advice_fallback(w):
    if w["kind"] == "not_claimed":
        return (f"'{w['subject']}' is on your do-not-claim list. Leave it out unless it is now true "
                "and you can point to evidence.")
    if w["kind"] == "keyword":
        return (f"The job asks for '{w['subject']}' and your CV has no evidence for it. If you have it, "
                "add one line with what you did and a result. If not, leave it out.")
    if w["kind"] == "evidence":
        return f"Add a measurable result to '{w['subject']}' (how many, how fast, how much)."
    return f"Requirement not covered: {w['subject']}."


def _advice(facts, weaknesses, use_llm):
    """Deterministic advice for all; an LLM may reword the rest. Blocked skills never go to the LLM."""
    for w in weaknesses:
        if any(_tailor._has_term(w["subject"], n) or _tailor._has_term(n, w["subject"])
               for n in facts.get("not_claimed", [])):
            w["kind"] = "not_claimed"  # a requirement that names a blocked skill is blocked too
        w["advice"] = _advice_fallback(w)
    todo = [w for w in weaknesses if w["kind"] != "not_claimed"]
    if not (use_llm and todo and _llm.available()):
        return False
    try:
        lines = "\n".join(f"- {w['subject']} ({w['kind']})" for w in todo)
        text = _llm.complete(
            "A CV scored badly on these points against a job. For each, write ONE plain sentence "
            "telling the candidate what honest evidence would fix it. Start each with 'Only if true:'. "
            "Never suggest claiming anything untrue or anything in: "
            f"{', '.join(facts.get('not_claimed', []))}. "
            "Return one line per point, in order, no numbering.\n" + lines, max_tokens=800)
        out = [ln.strip("- ").strip() for ln in text.splitlines() if ln.strip()]
        banned = facts.get("not_claimed", [])
        if len(out) != len(todo) or any(_tailor._has_term(t, n) for t in out for n in banned):
            return False
        for w, t in zip(todo, out):
            w["advice"] = t
        return True
    except Exception:
        return False  # keep the deterministic advice


def score(facts, job, use_llm=True):
    keywords = list(dict.fromkeys(k.strip() for k in job.get("keywords", []) if k.strip()))
    reqs = [r for r in job.get("requirements", []) if r.strip()]
    req_text = " ".join(reqs)
    rows = [keyword_row(facts, kw, _tailor._has_term(req_text, kw)) for kw in keywords]
    by_kw = {r["keyword"]: r for r in rows}
    req_rows = [requirement_row(r, by_kw) for r in reqs]
    checkable = [r for r in req_rows if r["strength"] is not None]
    kw_score = _weighted(rows)
    req_score = (sum(r["strength"] for r in checkable) / len(checkable)) if checkable else kw_score
    ev_score, ev_gaps = evidence_quality(facts)
    cats = [
        {"name": "Keywords", "score": round(100 * kw_score), "weight": WEIGHTS["keywords"]},
        {"name": "Requirements", "score": round(100 * req_score), "weight": WEIGHTS["requirements"]},
        {"name": "Evidence (XYZ results)", "score": round(100 * ev_score), "weight": WEIGHTS["evidence"]},
    ]
    overall = round(sum(c["score"] * c["weight"] for c in cats)) if rows or reqs else 0

    weaknesses = [{"kind": "not_claimed" if r["state"] == "not_claimed" else "keyword",
                   "subject": r["keyword"], "severity": "high" if r["importance"] == 2 else "medium"}
                  for r in rows if r["strength"] < 1]
    weaknesses += [{"kind": "requirement", "subject": r["requirement"], "severity": "high"}
                   for r in checkable if r["strength"] < 0.5]
    by_id = {f["id"]: f for f in facts["facts"]}
    weaknesses += [{"kind": "evidence", "subject": by_id[i]["text"], "severity": "medium"} for i in ev_gaps]
    weaknesses.sort(key=lambda w: w["severity"] != "high")
    used_llm = _advice(facts, weaknesses, use_llm)
    return {"overall": overall, "categories": cats, "heatmap": rows, "requirements": req_rows,
            "weaknesses": weaknesses, "used_llm": used_llm}


# ---- API -------------------------------------------------------------------------------------

class JobIn(BaseModel):
    title: str = ""
    company: str = ""
    description: str = ""
    keywords: list[str] = Field(default_factory=list)
    requirements: list[str] = Field(default_factory=list)


class ScoreRequest(BaseModel):
    job: JobIn | None = None


def _facts():
    return _tailor.load_facts()


def _job(req):
    if req.job is not None:
        return req.job.model_dump()
    try:
        import jobreader
    except ImportError:
        from server import jobreader
    if jobreader._latest is None:
        raise HTTPException(404, "no job yet: POST /api/job or send {\"job\": {...}}")
    return jobreader._latest


@router.post("/api/score")
def post_score(req: ScoreRequest):
    job = _job(req)
    if not job.get("keywords") and not job.get("requirements"):
        raise HTTPException(400, "job has no keywords or requirements to score against")
    return {**score(_facts(), job), "job": {"title": job.get("title"), "company": job.get("company")}}


@router.post("/api/rewrite")
def post_rewrite(req: ScoreRequest):
    """Tailored CV and cover letter for the job. Only facts the CV proves are written."""
    job = _job(req)
    return _tailor.tailor(_facts(), job)

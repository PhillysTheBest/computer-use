"""Tailor a CV and cover letter to one job, claiming only what the CV facts prove (issue #47).

tailor(facts, job) -> {cv_markdown, cover_letter, matched_keywords, unproven_keywords,
xyz_gaps, trace, used_llm}

* The CV is stacked for the job: a profile line, experience bullets ordered by how well they
  match the job's keywords (matched keywords in bold), projects, education, skills with the
  job's skills first, and one Harvard reference. Bullets keep Google's XYZ shape ("Accomplished
  X, as measured by Y, by doing Z") because the facts are written that way.
* Every line traces to fact ids in `trace`; the markdown stays clean (Harvard in-text cite
  with the CV line number only).
* Job keywords the facts cannot prove go in `unproven_keywords` and are never written. Anything
  in facts["not_claimed"] is also never written. A role with no measured achievement is listed
  in `xyz_gaps` for the user instead of putting a placeholder in the CV.
* An LLM may polish the wording. Its draft is discarded if it mentions a blocked term or
  contains a number the facts do not contain.
load_facts() merges contracts/facts.json (the form fields) with data/cv-extra.json (richer
fictional CV detail used only for tailoring and scoring).
Idea from JobAgent's cover-letter service (rewritten here, no code copied); see docs/reuse-log.md.
"""
import json
import re
from datetime import date
from pathlib import Path

try:
    import llm as _llm
except ImportError:  # imported as server.tailor
    from server import llm as _llm

REPO_ROOT = Path(__file__).resolve().parents[1]


def load_facts():
    facts = json.loads((REPO_ROOT / "contracts" / "facts.json").read_text(encoding="utf-8-sig"))
    extra = REPO_ROOT / "data" / "cv-extra.json"
    if extra.exists():
        facts["facts"] = facts["facts"] + json.loads(extra.read_text(encoding="utf-8-sig"))["facts"]
    return facts


def _norm(s):
    return re.sub(r"[^a-z0-9+#. ]+", " ", str(s).lower()).strip()


def _has_term(text, term):
    t = _norm(term)
    return bool(t) and re.search(r"(?<![a-z0-9])" + re.escape(t) + r"(?![a-z0-9])", _norm(text)) is not None


def _surname(facts):
    if facts.get("surname"):
        return facts["surname"]
    name = (facts.get("candidate") or "").strip()
    return name.split()[-1] if name else "Candidate"


def match_keywords(facts, keywords):
    """Split job keywords into (matched with fact ids, unproven)."""
    matched, unproven = {}, []
    for kw in keywords:
        ids = [f["id"] for f in facts["facts"] if _has_term(f.get("text", ""), kw)]
        if ids and not any(_has_term(kw, n) or _has_term(n, kw) for n in facts.get("not_claimed", [])):
            matched[kw] = ids
        else:
            unproven.append(kw)
    return matched, unproven


def _line(fact):
    return fact["source"].replace("cv:line ", "l.")


def _bold(text, matched):
    for kw in sorted(matched, key=len, reverse=True):
        text = re.sub(r"(?<![A-Za-z0-9*])(" + re.escape(kw) + r")(?![A-Za-z0-9*])", r"**\1**", text, flags=re.I)
    return text


def _relevance(fact, matched):
    return sum(1 for kw in matched if _has_term(fact.get("text", ""), kw))


def _sentence(text):
    text = text.strip()
    return text if text.endswith((".", "!", "?")) else text + "."


def _deterministic_cv(facts, matched, job, year):
    by_kind = {}
    for f in facts["facts"]:
        by_kind.setdefault(f.get("kind"), []).append(f)
    sur = _surname(facts)
    name = facts.get("candidate", "Candidate")
    contact = " | ".join(f["text"] for f in by_kind.get("contact", []))
    trace, gaps = {}, []

    def cite(f):
        trace.setdefault(f["id"], f["source"])
        return f"({sur}, {year}, {_line(f)})"

    lines = [f"# {name}", contact, ""]

    # Profile: facts only, leading with what this job asks for.
    edu = by_kind.get("education", [])
    roles = by_kind.get("role", [])
    bits = []
    if edu:
        bits.append(_sentence(edu[0]["text"]))
    if roles:
        bits.append(_sentence(roles[0]["text"]))
    if matched:
        bits.append(f"Strongest match for this role: {', '.join(list(matched)[:5])}.")
    if bits:
        lines += ["## Profile", " ".join(bits), ""]

    lines.append("## Experience")
    achievements = by_kind.get("achievement", [])
    for r in roles:
        mine = [a for a in achievements if a.get("of") == r["id"]]
        lines.append(f"**{r['text']}** {cite(r)}")
        for a in sorted(mine, key=lambda a: -_relevance(a, matched)):
            lines.append(f"- {_bold(_sentence(a['text']), matched)} {cite(a)}")
        if not mine:
            gaps.append(f"{r['id']}: add a measurable result (Y) for '{r['text']}'")
    lines.append("")

    projects = by_kind.get("project", [])
    if projects:
        lines.append("## Projects")
        lines += [f"- {_bold(_sentence(f['text']), matched)} {cite(f)}" for f in projects]
        lines.append("")
    if edu:
        lines += ["## Education"] + [f"- {f['text']} {cite(f)}" for f in edu] + [""]
    others = [a for a in achievements if not a.get("of")]
    if others:
        lines += ["## Leadership"] + [f"- {_sentence(f['text'])} {cite(f)}" for f in others] + [""]

    skills = by_kind.get("skill", [])
    if skills:
        items = [i.strip() for f in skills for i in f["text"].split(",") if i.strip()]
        hit = [i for i in items if any(_has_term(i, kw) or _has_term(kw, i) for kw in matched)]
        rest = [i for i in items if i not in hit]
        lines.append("## Skills")
        if hit:
            lines.append(f"- **Matched to this role:** {', '.join(hit)}")
        if rest:
            lines.append(f"- **Also:** {', '.join(rest)}")
        for f in skills:
            trace.setdefault(f["id"], f["source"])
        lines.append("")
    for f in by_kind.get("date", []):
        lines += ["## Availability", f"{f['text']} {cite(f)}", ""]

    cited = sorted({int(s.split()[-1]) for s in trace.values()})
    lines += ["## References (Harvard)",
              f"- {sur}, {(name.split() or ['C'])[0][0]}. ({year}) *Curriculum vitae*, lines {', '.join(str(n) for n in cited)}."]
    return "\n".join(lines), gaps, trace


def _deterministic_letter(facts, job, matched, year):
    name = facts.get("candidate", "Candidate")
    sur = _surname(facts)
    by_kind = {}
    for f in facts["facts"]:
        by_kind.setdefault(f.get("kind"), []).append(f)
    role = (by_kind.get("role") or [None])[0]
    ranked = sorted((a for a in by_kind.get("achievement", []) if a.get("of")),
                    key=lambda a: -_relevance(a, matched))[:2]
    company, title = job.get("company", "your company"), job.get("title", "advertised")
    out = [f"Dear hiring team at {company},", ""]
    opener = f"I am applying for the {title} role at {company}."
    if role:
        opener += f" My most recent experience: {role['text']} ({sur}, {year}, {_line(role)})."
    out.append(opener)
    if ranked:
        out += ["", "Two results I am proud of:"]
        out += [f"- {_sentence(a['text'])} ({sur}, {year}, {_line(a)})" for a in ranked]
    if matched:
        out += ["", f"Your posting asks for {', '.join(list(matched)[:4])}, which I have used in the work above."]
    out += ["", "I have only described what my CV shows, and I am glad to talk through any of it.", "",
            "Kind regards,", name]
    return "\n".join(out)


def _violates(text, facts, unproven, job=None):
    """Banned terms the text claims. The job's own title and company are removed first: naming the
    role you apply for ("the Kubernetes Platform Engineer role") is not claiming the skill."""
    for name in ((job or {}).get("title"), (job or {}).get("company")):
        if name:
            text = re.sub(re.escape(name), " ", text, flags=re.IGNORECASE)
    banned = list(facts.get("not_claimed", [])) + list(unproven)
    return [b for b in banned if _has_term(text, b)]


def _invented_numbers(text, facts, year):
    """Numbers in an LLM draft that no fact contains (e.g. 'cut latency by 40%', 'a team of 5').

    XYZ bullets invite metrics, and the CV has none, so any new number is an invented claim.
    """
    allowed = {str(year)}
    for f in facts["facts"]:
        for key in ("id", "text", "value", "source"):
            allowed.update(re.findall(r"\d+", str(f.get(key, ""))))
    return sorted(set(re.findall(r"\d+", text)) - allowed)


def _llm_ok(text, facts, unproven, job, year):
    return not _violates(text, facts, unproven, job) and not _invented_numbers(text, facts, year)


def _llm_draft(facts, job, matched, unproven, deterministic_cv, deterministic_letter):
    base = (f"Job: {job.get('title')} at {job.get('company')}\nKeywords: {', '.join(job.get('keywords', []))}\n"
            f"Never mention or imply: {', '.join(list(facts.get('not_claimed', [])) + unproven)}.\n"
            "Do not add any fact, employer, tool or number that is not already in the text below.\n")
    cv = _llm.complete(base + "Polish this CV's wording for the job. Keep the markdown structure, every number, "
                       "every in-text citation like (Rivera, 2026, l.16) and the References section exactly. "
                       "Bullets stay in the shape 'Accomplished X, as measured by Y, by doing Z'. Return only the CV."
                       "\n\nCV:\n" + deterministic_cv, max_tokens=1800)
    letter = _llm.complete(base + "Polish this cover letter for the job in under 180 words, plain and honest. "
                           "Keep citations and numbers exactly. Return only the letter.\n\nLetter:\n" + deterministic_letter,
                           max_tokens=700)
    return cv, letter


def tailor(facts, job, use_llm=True, year=None):
    year = year or date.today().year
    matched, unproven = match_keywords(facts, job.get("keywords", []))
    cv, gaps, trace = _deterministic_cv(facts, matched, job, year)
    letter = _deterministic_letter(facts, job, matched, year)
    used_llm = False
    if use_llm and _llm.available():
        try:
            llm_cv, llm_letter = _llm_draft(facts, job, matched, unproven, cv, letter)
            if _llm_ok(llm_cv, facts, unproven, job, year):
                cv, used_llm = llm_cv, True
            if _llm_ok(llm_letter, facts, unproven, job, year):
                letter, used_llm = llm_letter, True
        except Exception:
            pass  # keep the deterministic text
    return {"cv_markdown": cv, "cover_letter": letter, "matched_keywords": list(matched),
            "unproven_keywords": unproven, "xyz_gaps": gaps, "trace": trace, "used_llm": used_llm}

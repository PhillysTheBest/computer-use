"""Tailor a CV and cover letter to one job, claiming only what the CV facts prove (issue #47).

tailor(facts, job) -> {cv_markdown, cover_letter, matched_keywords, unproven_keywords,
xyz_gaps, used_llm}

* Every CV line cites fact ids and a Harvard-style in-text source, e.g. (Rivera, 2026, cv:line 6).
* Bullets follow Google's XYZ shape: "Accomplished X, as measured by Y, by doing Z". The CV
  holds no metrics, so Y is never invented: a missing Y is listed in `xyz_gaps` for the user.
* Job keywords the facts cannot prove are returned in `unproven_keywords` and never written.
  Anything in facts["not_claimed"] is also never written. An LLM draft that mentions one is
  discarded and the deterministic text is used instead.
Idea from JobAgent's cover-letter service (rewritten here, no code copied); see docs/reuse-log.md.
"""
import re
from datetime import date

try:
    import llm as _llm
except ImportError:  # imported as server.tailor
    from server import llm as _llm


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


def _cite(facts, ids, year):
    by_id = {f["id"]: f for f in facts["facts"]}
    srcs = ", ".join(by_id[i]["source"] for i in ids if i in by_id)
    return f"({_surname(facts)}, {year}, {srcs}) [{', '.join(ids)}]"


def _xyz_bullet(fact, skill_facts, cite):
    # X = what was achieved, Z = how (skills used). Y (the measure) is not in the CV.
    how = "; ".join(f["text"] for f in skill_facts)
    z = f" by using {how}" if how else ""
    return f"- Accomplished: {fact['text']}, as measured by [add a measurable result]{z}. {cite}"


def _deterministic_cv(facts, matched, year):
    by_kind = {}
    for f in facts["facts"]:
        by_kind.setdefault(f.get("kind"), []).append(f)
    name = facts.get("candidate", "Candidate")
    contact = " | ".join(f["text"] for f in by_kind.get("contact", []))
    skills = by_kind.get("skill", [])
    lines = [f"# {name}", contact, ""]
    if matched:
        lines += ["## Relevant to this role", ", ".join(matched), ""]
    lines.append("## Experience")
    gaps = []
    for r in by_kind.get("role", []):
        used = [s for s in skills if any(s["id"] in ids for ids in matched.values())] or skills
        ids = [r["id"]] + [s["id"] for s in used]
        lines.append(_xyz_bullet(r, used, _cite(facts, ids, year)))
        gaps.append(f"{r['id']}: add a measurable result (Y) for '{r['text']}'")
    if skills:
        lines += ["", "## Skills", "; ".join(s["text"] for s in skills) + " " + _cite(facts, [s["id"] for s in skills], year)]
    for f in by_kind.get("date", []):
        lines += ["", "## Availability", f["text"] + " " + _cite(facts, [f["id"]], year)]
    srcs = sorted({f["source"] for f in facts["facts"]})
    lines += ["", "## References (Harvard)"]
    initial = (name.split() or ["C"])[0][0]
    lines += [f"- {_surname(facts)}, {initial}. ({year}) *Curriculum vitae*, {s}." for s in srcs]
    return "\n".join(lines), gaps


def _deterministic_letter(facts, job, matched, year):
    name = facts.get("candidate", "Candidate")
    role = next((f for f in facts["facts"] if f.get("kind") == "role"), None)
    kws = ", ".join(list(matched)[:4])
    para = f"Dear hiring team at {job.get('company', 'your company')},\n\n"
    para += f"I am applying for the {job.get('title', 'advertised')} role."
    if role:
        para += f" My experience: {role['text']} {_cite(facts, [role['id']], year)}."
    if kws:
        para += f" It covers {kws}, which your posting asks for."
    para += "\n\nI have not claimed anything beyond what my CV shows, and I am happy to answer any question about it.\n\nKind regards,\n" + name
    return para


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
    facts_text = "\n".join(f"[{f['id']}] {f['text']} ({f['source']})" for f in facts["facts"])
    base = (f"Facts (the ONLY things you may claim, cite ids):\n{facts_text}\n\n"
            f"Job: {job.get('title')} at {job.get('company')}\nKeywords: {', '.join(job.get('keywords', []))}\n"
            f"Never mention or imply: {', '.join(list(facts.get('not_claimed', [])) + unproven)}.\n")
    cv = _llm.complete(base + "Rewrite this CV for the job. Use Google XYZ bullets (Accomplished X as measured "
                       "by Y by doing Z; write [add a measurable result] if Y is unknown, never invent numbers). "
                       "Cite fact ids and Harvard in-text sources like (Surname, Year, cv:line N). End with a "
                       "Harvard References section.\n\nCurrent CV:\n" + deterministic_cv)
    letter = _llm.complete(base + "Write a cover letter for this job, under 180 words, plain and honest, using only "
                           "the facts above.\n\nDraft:\n" + deterministic_letter)
    return cv, letter


def tailor(facts, job, use_llm=True, year=None):
    year = year or date.today().year
    matched, unproven = match_keywords(facts, job.get("keywords", []))
    cv, gaps = _deterministic_cv(facts, matched, year)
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
            "unproven_keywords": unproven, "xyz_gaps": gaps, "used_llm": used_llm}

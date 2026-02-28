"""ats_scorer.py — Weighted ATS scoring engine."""

from typing import Dict, Any

WEIGHTS = {
    "semantic":    0.30,
    "technical":   0.30,
    "soft":        0.10,
    "certs":       0.10,
    "experience":  0.10,
    "education":   0.10,
}
EDU_RANK = {"Not specified": 0, "Associate/Diploma": 1, "Bachelor's": 2, "Master's": 3, "PhD": 4}


def _ratio(matched: int, total: int) -> float:
    return 1.0 if total == 0 else min(matched / total, 1.0)


def score_components(kw: Dict, sim: Dict) -> Dict:
    tech_score = _ratio(len(kw["matched"]["technical"]),    len(kw["jd_skills"]["technical"]))
    soft_score = _ratio(len(kw["matched"]["soft"]),         len(kw["jd_skills"]["soft"]))
    cert_score = _ratio(len(kw["matched"]["certifications"]),len(kw["jd_skills"]["certifications"]))

    # Experience
    ry, jy = kw["resume_years"], kw["jd_years"]
    if jy == 0:       exp_score, exp_note = 1.0, "No specific requirement."
    elif ry == 0:     exp_score, exp_note = 0.5, f"JD requires {jy}+ yrs — not stated in resume."
    elif ry >= jy:    exp_score, exp_note = 1.0, f"✅ {ry} yrs meets {jy} yrs requirement."
    else:             exp_score, exp_note = ry/jy, f"⚠️ {ry} yrs vs {jy} yrs required."

    # Education
    re_lvl = EDU_RANK.get(kw["resume_edu"], 0)
    jd_lvl = EDU_RANK.get(kw["jd_edu"], 0)
    if jd_lvl == 0:   edu_score, edu_note = 1.0, "No specific requirement."
    elif re_lvl >= jd_lvl: edu_score, edu_note = 1.0, f"✅ {kw['resume_edu']} meets {kw['jd_edu']}."
    else:             edu_score, edu_note = 0.5, f"⚠️ {kw['resume_edu']} vs {kw['jd_edu']} required."

    return {
        "semantic":   {"score": sim["overall_score"], "percent": sim["overall_percent"]},
        "technical":  {"score": tech_score, "percent": round(tech_score*100,1),
                       "matched": kw["matched"]["technical"], "missing": kw["missing"]["technical"]},
        "soft":       {"score": soft_score, "percent": round(soft_score*100,1),
                       "matched": kw["matched"]["soft"],      "missing": kw["missing"]["soft"]},
        "certs":      {"score": cert_score, "percent": round(cert_score*100,1),
                       "matched": kw["matched"]["certifications"], "missing": kw["missing"]["certifications"]},
        "experience": {"score": exp_score, "percent": round(exp_score*100,1), "note": exp_note,
                       "resume_years": ry, "jd_years": jy},
        "education":  {"score": edu_score, "percent": round(edu_score*100,1), "note": edu_note,
                       "resume_edu": kw["resume_edu"], "jd_edu": kw["jd_edu"]},
    }


def compute_final(comps: Dict) -> float:
    total = (
        comps["semantic"]["score"]   * WEIGHTS["semantic"] +
        comps["technical"]["score"]  * WEIGHTS["technical"] +
        comps["soft"]["score"]       * WEIGHTS["soft"] +
        comps["certs"]["score"]      * WEIGHTS["certs"] +
        comps["experience"]["score"] * WEIGHTS["experience"] +
        comps["education"]["score"]  * WEIGHTS["education"]
    )
    return round(total * 100, 1)


def get_grade(score: float) -> tuple:
    if score >= 85: return "A", "Excellent Match",  "#22c55e"
    if score >= 70: return "B", "Good Match",       "#84cc16"
    if score >= 55: return "C", "Fair Match",       "#f59e0b"
    if score >= 40: return "D", "Weak Match",       "#f97316"
    return              "F",   "Poor Match",        "#ef4444"


def generate_suggestions(comps: Dict, score: float) -> list:
    suggestions = []
    miss_tech = comps["technical"]["missing"]
    if miss_tech:
        top5 = ", ".join(miss_tech[:5])
        suggestions.append({"type": "tech",  "text": f"Add missing skills to your Skills section: {top5}" + (f" (+{len(miss_tech)-5} more)" if len(miss_tech)>5 else "")})
    miss_soft = comps["soft"]["missing"]
    if miss_soft:
        suggestions.append({"type": "soft",  "text": f"Weave these soft skills into bullet points: {', '.join(miss_soft[:3])}"})
    miss_cert = comps["certs"]["missing"]
    if miss_cert:
        suggestions.append({"type": "cert",  "text": f"Certifications gap: {', '.join(miss_cert)}"})
    if comps["experience"]["score"] < 1.0 and comps["experience"]["jd_years"] > 0:
        suggestions.append({"type": "exp",   "text": comps["experience"]["note"]})
    if comps["semantic"]["score"] < 0.6:
        suggestions.append({"type": "sem",   "text": "Rewrite your summary to mirror the JD's language and priorities."})
    if score < 70:
        suggestions.append({"type": "gen",   "text": "Tailor your resume specifically for this role — avoid generic resumes."})
    if not suggestions:
        suggestions.append({"type": "good",  "text": "Strong match! Add quantified achievements (e.g., 'improved X by 30%') to stand out further."})
    return suggestions


def full_ats_score(resume_text: str, jd_text: str, kw: Dict, sim: Dict) -> Dict[str, Any]:
    comps = score_components(kw, sim)
    score = compute_final(comps)
    grade, label, color = get_grade(score)
    return {
        "final_score": score, "grade": grade, "label": label, "color": color,
        "weights": WEIGHTS, "components": comps,
        "suggestions": generate_suggestions(comps, score),
        "tfidf_missing": kw.get("tfidf_missing", []),
    }
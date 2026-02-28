"""keyword_extractor.py — Skills taxonomy, TF-IDF, and gap analysis."""

import re
from collections import Counter
from typing import Set, Dict

TECH_SKILLS = {
    "python","java","javascript","typescript","c++","c#","go","rust","ruby","php",
    "swift","kotlin","scala","r","matlab","react","angular","vue","nextjs","nodejs",
    "express","django","flask","fastapi","html","css","graphql","rest api","restful",
    "machine learning","deep learning","nlp","natural language processing",
    "computer vision","tensorflow","pytorch","keras","scikit-learn","pandas","numpy",
    "opencv","huggingface","transformers","bert","gpt","llm","langchain","rag",
    "sql","mysql","postgresql","mongodb","redis","cassandra","elasticsearch",
    "oracle","sqlite","dynamodb","aws","azure","gcp","google cloud","docker",
    "kubernetes","terraform","ansible","jenkins","github actions","ci/cd",
    "linux","bash","spark","hadoop","airflow","kafka","dbt","snowflake","bigquery",
    "etl","data pipeline","git","github","gitlab","jira","figma","jupyter",
    "android","ios","react native","flutter","excel","tableau","power bi",
    "spring","spring boot","microservices","api gateway","oauth","jwt",
}

SOFT_SKILLS = {
    "communication","leadership","teamwork","collaboration","problem solving",
    "critical thinking","time management","project management","agile","scrum",
    "kanban","attention to detail","adaptability","creativity","analytical",
    "presentation","mentoring","stakeholder management","cross-functional",
    "strategic thinking","decision making","self-motivated","ownership",
}

CERTIFICATIONS = {
    "aws certified","azure certified","google certified","pmp","cissp","ceh",
    "comptia","ccna","ccnp","certified scrum master","csm","safe","itil",
    "tensorflow developer","gcp certified","microsoft certified",
}

EDUCATION_LEVELS = {"not specified":0,"associate/diploma":1,"bachelor's":2,"master's":3,"phd":4}


def normalize(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s\+\#\/\.]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def extract_skills(text: str) -> Dict[str, Set[str]]:
    norm = normalize(text)
    tech  = {s for s in TECH_SKILLS        if re.search(r"\b" + re.escape(s) + r"\b", norm)}
    soft  = {s for s in SOFT_SKILLS        if re.search(r"\b" + re.escape(s) + r"\b", norm)}
    certs = {s for s in CERTIFICATIONS     if re.search(r"\b" + re.escape(s) + r"\b", norm)}
    return {"technical": tech, "soft": soft, "certifications": certs}


def extract_tfidf_keywords(resume_text: str, jd_text: str, top_n: int = 25) -> Dict:
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        import numpy as np
        vec = TfidfVectorizer(ngram_range=(1, 2), stop_words="english", max_features=200)
        mat = vec.fit_transform([jd_text, resume_text])
        names = vec.get_feature_names_out()
        jd_scores = mat[0].toarray()[0]
        top_idx = np.argsort(jd_scores)[::-1][:top_n]
        jd_kw = {names[i]: round(float(jd_scores[i]), 4) for i in top_idx if jd_scores[i] > 0}
        res_scores = mat[1].toarray()[0]
        res_kw = {names[i]: round(float(res_scores[i]), 4)
                  for i in np.argsort(res_scores)[::-1][:top_n] if res_scores[i] > 0}
        return {"jd": jd_kw, "resume": res_kw}
    except Exception:
        return {"jd": {}, "resume": {}}


def extract_years(text: str) -> int:
    hits = re.findall(r"(\d+)\+?\s+years?\s+(?:of\s+)?experience", text, re.IGNORECASE)
    return max([int(h) for h in hits], default=0)


def extract_edu_level(text: str) -> str:
    norm = normalize(text)
    if re.search(r"\b(phd|doctorate)\b", norm): return "PhD"
    if re.search(r"\b(master|m\.s|m\.sc|m\.tech|mba)\b", norm): return "Master's"
    if re.search(r"\b(bachelor|b\.s|b\.sc|b\.tech|b\.e|undergraduate)\b", norm): return "Bachelor's"
    if re.search(r"\b(associate|diploma|certificate)\b", norm): return "Associate/Diploma"
    return "Not specified"


def full_keyword_analysis(resume_text: str, jd_text: str) -> Dict:
    r_skills = extract_skills(resume_text)
    j_skills = extract_skills(jd_text)
    tfidf    = extract_tfidf_keywords(resume_text, jd_text)

    tech_match   = sorted(r_skills["technical"]      & j_skills["technical"])
    tech_missing = sorted(j_skills["technical"]      - r_skills["technical"])
    soft_match   = sorted(r_skills["soft"]           & j_skills["soft"])
    soft_missing = sorted(j_skills["soft"]           - r_skills["soft"])
    cert_match   = sorted(r_skills["certifications"] & j_skills["certifications"])
    cert_missing = sorted(j_skills["certifications"] - r_skills["certifications"])

    tfidf_missing = sorted(set(tfidf["jd"]) - set(tfidf["resume"]))[:15]

    return {
        "resume_skills": r_skills, "jd_skills": j_skills,
        "matched":  {"technical": tech_match, "soft": soft_match, "certifications": cert_match},
        "missing":  {"technical": tech_missing,"soft": soft_missing,"certifications": cert_missing},
        "tfidf": tfidf, "tfidf_missing": tfidf_missing,
        "resume_years": extract_years(resume_text),
        "jd_years":     extract_years(jd_text),
        "resume_edu":   extract_edu_level(resume_text),
        "jd_edu":       extract_edu_level(jd_text),
    }
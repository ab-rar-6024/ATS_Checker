"""similarity.py — SBERT semantic similarity with TF-IDF fallback."""

import re
from typing import List


def get_sentences(text: str) -> List[str]:
    parts = re.split(r"(?<=[.!?])\s+|\n", text)
    return [s.strip() for s in parts if len(s.strip()) > 20]


def compute_similarity(resume_text: str, jd_text: str) -> dict:
    try:
        from sentence_transformers import SentenceTransformer, util
        model = SentenceTransformer("all-MiniLM-L6-v2")
        r_emb = model.encode(resume_text, convert_to_tensor=True)
        j_emb = model.encode(jd_text, convert_to_tensor=True)
        score = float(util.cos_sim(r_emb, j_emb)[0][0])

        jd_sents  = get_sentences(jd_text)[:10]
        res_sents = get_sentences(resume_text)
        top_matches = []
        if jd_sents and res_sents:
            jd_embs  = model.encode(jd_sents, convert_to_tensor=True)
            res_embs = model.encode(res_sents, convert_to_tensor=True)
            scores   = util.cos_sim(jd_embs, res_embs)
            for i, js in enumerate(jd_sents):
                best_s = float(scores[i].max())
                best_i = int(scores[i].argmax())
                top_matches.append({
                    "jd": js[:120], "resume": res_sents[best_i][:120],
                    "score": round(best_s, 3)
                })
            top_matches.sort(key=lambda x: x["score"], reverse=True)

        return {
            "method": "SBERT all-MiniLM-L6-v2",
            "overall_score": round(score, 4),
            "overall_percent": round(score * 100, 2),
            "top_matches": top_matches[:5],
        }
    except ImportError:
        return _tfidf_similarity(resume_text, jd_text)


def _tfidf_similarity(resume_text: str, jd_text: str) -> dict:
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity
        vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
        mat = vec.fit_transform([jd_text, resume_text])
        score = float(cosine_similarity(mat[0], mat[1])[0][0])
        return {"method": "TF-IDF (fallback)", "overall_score": round(score, 4),
                "overall_percent": round(score * 100, 2), "top_matches": []}
    except Exception as e:
        return {"method": "Error", "overall_score": 0.0, "overall_percent": 0.0,
                "top_matches": [], "error": str(e)}
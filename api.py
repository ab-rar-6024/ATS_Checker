"""
api.py — FastAPI backend for Resume ATS Score Checker
Run: uvicorn api:app --reload --port 8000
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse, FileResponse, Response
from fastapi.middleware.cors import CORSMiddleware
import base64

from parser.resume_parser    import extract_text, detect_sections, extract_contact_info
from nlp.keyword_extractor   import full_keyword_analysis
from nlp.similarity          import compute_similarity
from scorer.ats_scorer       import full_ats_score
from nlp.resume_upgrader     import (
    upgrade_resume_text,
    generate_upgraded_docx,
    compute_upgrade_delta,
)

app = FastAPI(title="Resume ATS Score Checker", version="2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_methods=["*"], allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
def root():
    return FileResponse("static/index.html")


@app.post("/api/analyze")
async def analyze(
    resume: UploadFile = File(...),
    jd:     str        = Form(...),
):
    """Analyze resume vs JD. Returns score + upgraded resume."""
    try:
        file_bytes   = await resume.read()
        resume_text  = extract_text(file_bytes, resume.filename)
        sections     = detect_sections(resume_text)
        contact_info = extract_contact_info(resume_text)

        kw_analysis  = full_keyword_analysis(resume_text, jd)
        sim_result   = compute_similarity(resume_text, jd)
        ats_report   = full_ats_score(resume_text, jd, kw_analysis, sim_result)

        # Generate upgraded resume
        upgraded_text = upgrade_resume_text(resume_text, sections, kw_analysis, jd)
        upgraded_docx = generate_upgraded_docx(upgraded_text, resume.filename)

        # Project score after upgrade
        delta = compute_upgrade_delta(ats_report["final_score"], kw_analysis, sim_result)

        return JSONResponse({
            "status": "ok",
            "original": {
                "text":          resume_text,
                "sections":      {k: v[:300] for k, v in sections.items()},  # Truncate for JSON
                "contact_info":  contact_info,
                "score":         ats_report,
            },
            "upgraded": {
                "text":           upgraded_text,
                "docx_b64":       base64.b64encode(upgraded_docx).decode("utf-8"),
                "projected_score": delta,
            },
            "keywords": {
                "matched_tech":   kw_analysis["matched"]["technical"],
                "missing_tech":   kw_analysis["missing"]["technical"],
                "matched_soft":   kw_analysis["matched"]["soft"],
                "missing_soft":   kw_analysis["missing"]["soft"],
                "matched_certs":  kw_analysis["matched"]["certifications"],
                "missing_certs":  kw_analysis["missing"]["certifications"],
                "tfidf_missing":  kw_analysis["tfidf_missing"],
            },
        })

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/score-only")
async def score_only(
    resume: UploadFile = File(...),
    jd:     str        = Form(...),
):
    """Quick score check (for upgraded resume re-check)."""
    try:
        file_bytes  = await resume.read()
        resume_text = extract_text(file_bytes, resume.filename)
        kw          = full_keyword_analysis(resume_text, jd)
        sim         = compute_similarity(resume_text, jd)
        report      = full_ats_score(resume_text, jd, kw, sim)
        return JSONResponse({
            "status": "ok",
            "score":  report,
            "keywords": {
                "matched_tech": kw["matched"]["technical"],
                "missing_tech": kw["missing"]["technical"],
            }
        })
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
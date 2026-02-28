"""resume_parser.py — Extract text from PDF/DOCX/TXT and detect sections."""

import re
import io
from pathlib import Path


def extract_text_from_pdf(file_bytes: bytes) -> str:
    try:
        import pdfplumber
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            return "\n".join(page.extract_text() or "" for page in pdf.pages).strip()
    except ImportError:
        raise ImportError("pdfplumber not installed.")


def extract_text_from_docx(file_bytes: bytes) -> str:
    try:
        import docx
        doc = docx.Document(io.BytesIO(file_bytes))
        return "\n".join(p.text for p in doc.paragraphs if p.text.strip())
    except ImportError:
        raise ImportError("python-docx not installed.")


def extract_text(file_bytes: bytes, filename: str) -> str:
    ext = filename.rsplit(".", 1)[-1].lower()
    if ext == "pdf":
        return extract_text_from_pdf(file_bytes)
    elif ext in ("docx", "doc"):
        return extract_text_from_docx(file_bytes)
    elif ext == "txt":
        return file_bytes.decode("utf-8", errors="ignore")
    raise ValueError(f"Unsupported format: {ext}")


SECTION_PATTERNS = {
    "contact":        r"\b(contact|personal info)\b",
    "summary":        r"\b(summary|objective|about me|professional summary|profile)\b",
    "skills":         r"\b(skills?|technical skills?|core competencies|expertise|technologies)\b",
    "experience":     r"\b(experience|work history|employment|professional experience)\b",
    "education":      r"\b(education|academic|qualifications?|degree)\b",
    "projects":       r"\b(projects?|portfolio)\b",
    "certifications": r"\b(certifications?|certificates?|licenses?)\b",
    "awards":         r"\b(awards?|honors?|achievements?)\b",
}


def detect_sections(text: str) -> dict:
    lines = text.split("\n")
    sections = {}
    current = "header"
    buf = []
    for line in lines:
        s = line.strip()
        matched = None
        if s and len(s) < 60:
            for name, pat in SECTION_PATTERNS.items():
                if re.search(pat, s, re.IGNORECASE):
                    matched = name
                    break
        if matched:
            sections[current] = "\n".join(buf).strip()
            current = matched
            buf = []
        else:
            buf.append(line)
    sections[current] = "\n".join(buf).strip()
    return {k: v for k, v in sections.items() if v}


def extract_contact_info(text: str) -> dict:
    email    = re.findall(r"[\w.+-]+@[\w-]+\.[a-zA-Z]{2,}", text)
    phone    = re.findall(r"(\+?\d[\d\s\-(). ]{7,}\d)", text)
    linkedin = re.findall(r"linkedin\.com/in/[\w\-]+", text, re.IGNORECASE)
    github   = re.findall(r"github\.com/[\w\-]+", text, re.IGNORECASE)
    return {
        "email":    email[0] if email else None,
        "phone":    phone[0].strip() if phone else None,
        "linkedin": linkedin[0] if linkedin else None,
        "github":   github[0] if github else None,
    }
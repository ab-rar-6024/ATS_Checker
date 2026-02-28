"""
resume_upgrader.py
Intelligently upgrades a resume to include missing keywords from a JD.
Produces both upgraded plain text and a downloadable DOCX.
"""

import re
import io
from typing import Dict, List


def _capitalize_words(text: str) -> str:
    return " ".join(w.capitalize() for w in text.split())


def upgrade_skills_section(original_skills_text: str, missing_tech: List[str], missing_soft: List[str]) -> str:
    """Append missing skills to the skills section."""
    if not missing_tech and not missing_soft:
        return original_skills_text

    upgraded = original_skills_text.rstrip()

    if missing_tech:
        # Check if there's already a technical subsection
        if re.search(r"technical|programming|languages?|tools?|frameworks?", upgraded, re.IGNORECASE):
            # Append to end of technical list
            tech_str = ", ".join(_capitalize_words(s) for s in missing_tech)
            upgraded += f"\n• Additional: {tech_str}"
        else:
            tech_str = " • ".join(_capitalize_words(s) for s in missing_tech)
            upgraded += f"\n• {tech_str}"

    if missing_soft:
        soft_str = ", ".join(_capitalize_words(s) for s in missing_soft)
        upgraded += f"\n• Soft Skills: {soft_str}"

    return upgraded


def upgrade_summary(original_summary: str, jd_text: str, missing_tech: List[str]) -> str:
    """Enhance summary to include JD keywords."""
    if not original_summary or len(original_summary.strip()) < 20:
        # Generate a summary from JD
        top_skills = ", ".join(missing_tech[:4]) if missing_tech else "relevant technologies"
        return (
            f"Results-driven professional with expertise in {top_skills}. "
            "Passionate about delivering high-quality solutions and collaborating "
            "cross-functionally to achieve business objectives."
        )

    summary = original_summary.strip()

    # Add top missing keywords naturally if not already present
    if missing_tech and len(missing_tech) >= 2:
        additions = [s for s in missing_tech[:3] if s.lower() not in summary.lower()]
        if additions:
            addition_str = " and ".join(_capitalize_words(a) for a in additions[:2])
            # Append to last sentence or add new sentence
            if summary.endswith("."):
                summary += f" Proficient in {addition_str}, with a focus on scalable and maintainable solutions."
            else:
                summary += f". Proficient in {addition_str}, with a focus on scalable and maintainable solutions."

    return summary


def upgrade_experience_section(experience_text: str, missing_soft: List[str]) -> str:
    """Enhance experience bullet points with soft skills and stronger verbs."""
    if not experience_text:
        return experience_text

    lines = experience_text.split("\n")
    upgraded_lines = []

    WEAK_VERBS = {
        "worked on":     "Engineered",
        "helped":        "Collaborated to",
        "did":           "Executed",
        "made":          "Developed",
        "handled":       "Managed",
        "was responsible for": "Led",
        "assisted":      "Supported",
    }

    soft_to_inject = list(missing_soft)[:2]
    injected_count = 0

    for line in lines:
        upgraded_line = line

        # Strengthen weak verbs
        for weak, strong in WEAK_VERBS.items():
            if weak in upgraded_line.lower():
                # Replace case-insensitively
                upgraded_line = re.sub(re.escape(weak), strong, upgraded_line, flags=re.IGNORECASE, count=1)
                break

        # Inject soft skill naturally into a bullet point (once per skill)
        if soft_to_inject and injected_count < len(soft_to_inject):
            stripped = upgraded_line.strip()
            if stripped.startswith(("•", "-", "*", "–")) and len(stripped) > 30:
                skill = soft_to_inject[injected_count]
                # Only inject if not already present
                if skill.lower() not in upgraded_line.lower():
                    upgraded_line = upgraded_line.rstrip(".")
                    upgraded_line += f", demonstrating strong {_capitalize_words(skill)} skills."
                    injected_count += 1

        upgraded_lines.append(upgraded_line)

    return "\n".join(upgraded_lines)


def add_missing_keywords_section(missing_tech: List[str], existing_sections: dict) -> str:
    """If there's no skills section, create one with missing keywords."""
    if "skills" in existing_sections:
        return ""
    if not missing_tech:
        return ""
    skills_str = " • ".join(_capitalize_words(s) for s in missing_tech[:12])
    return f"\nTECHNICAL SKILLS\n{skills_str}\n"


def upgrade_resume_text(original_text: str, sections: dict, kw_analysis: dict, jd_text: str) -> str:
    """
    Main upgrade function.
    Returns the full upgraded resume as plain text.
    """
    missing_tech = kw_analysis["missing"]["technical"][:12]
    missing_soft = kw_analysis["missing"]["soft"][:5]

    upgraded_sections = dict(sections)

    # 1. Upgrade summary
    if "summary" in upgraded_sections:
        upgraded_sections["summary"] = upgrade_summary(upgraded_sections["summary"], jd_text, missing_tech)
    elif "header" in upgraded_sections:
        # Try to add a summary after the header
        pass

    # 2. Upgrade skills
    if "skills" in upgraded_sections:
        upgraded_sections["skills"] = upgrade_skills_section(
            upgraded_sections["skills"], missing_tech, missing_soft
        )
    else:
        # Add a new skills section
        new_skills = add_missing_keywords_section(missing_tech, upgraded_sections)
        if new_skills:
            upgraded_sections["skills"] = "\n".join(_capitalize_words(s) for s in missing_tech[:12])

    # 3. Upgrade experience
    if "experience" in upgraded_sections:
        upgraded_sections["experience"] = upgrade_experience_section(
            upgraded_sections["experience"], missing_soft
        )

    # Rebuild full resume text in logical order
    order = ["header", "contact", "summary", "skills", "experience",
             "education", "projects", "certifications", "awards", "languages", "interests"]

    rebuilt_parts = []
    used_keys = set()

    for key in order:
        if key in upgraded_sections:
            section_text = upgraded_sections[key].strip()
            if section_text:
                if key not in ("header", "contact"):
                    rebuilt_parts.append(f"\n{key.upper()}\n{'─' * 40}")
                rebuilt_parts.append(section_text)
                used_keys.add(key)

    # Add any remaining sections not in order
    for key, text in upgraded_sections.items():
        if key not in used_keys and text.strip():
            rebuilt_parts.append(f"\n{key.upper()}\n{'─' * 40}")
            rebuilt_parts.append(text.strip())

    return "\n".join(rebuilt_parts)


def generate_upgraded_docx(upgraded_text: str, original_filename: str) -> bytes:
    """
    Generate a DOCX file from upgraded resume text.
    Returns bytes of the DOCX file.
    """
    try:
        from docx import Document
        from docx.shared import Pt, RGBColor, Inches
        from docx.enum.text import WD_ALIGN_PARAGRAPH

        doc = Document()

        # Style the document
        style = doc.styles["Normal"]
        style.font.name = "Calibri"
        style.font.size = Pt(11)

        # Set margins
        for section in doc.sections:
            section.top_margin    = Inches(0.75)
            section.bottom_margin = Inches(0.75)
            section.left_margin   = Inches(0.9)
            section.right_margin  = Inches(0.9)

        lines = upgraded_text.split("\n")

        for line in lines:
            stripped = line.strip()
            if not stripped:
                doc.add_paragraph()
                continue

            # Section headers (all caps lines)
            if stripped.isupper() and len(stripped) > 3 and "─" not in stripped:
                p = doc.add_paragraph()
                run = p.add_run(stripped)
                run.bold = True
                run.font.size = Pt(13)
                run.font.color.rgb = RGBColor(0x1a, 0x56, 0xdb)  # Blue accent
                p.paragraph_format.space_before = Pt(10)
                p.paragraph_format.space_after  = Pt(2)

            # Divider lines
            elif "─" in stripped:
                p = doc.add_paragraph()
                run = p.add_run("─" * 60)
                run.font.color.rgb = RGBColor(0xcc, 0xcc, 0xcc)
                run.font.size = Pt(8)

            # Bullet points
            elif stripped.startswith(("•", "-", "*", "–")):
                p = doc.add_paragraph(style="List Bullet")
                p.text = ""
                run = p.add_run(stripped.lstrip("•-*– ").strip())
                run.font.size = Pt(10.5)
                p.paragraph_format.space_after = Pt(1)

            # Regular lines
            else:
                p = doc.add_paragraph()
                run = p.add_run(stripped)
                run.font.size = Pt(10.5)
                p.paragraph_format.space_after = Pt(1)

        buf = io.BytesIO()
        doc.save(buf)
        return buf.getvalue()

    except ImportError:
        # Fallback: return plain text as bytes
        return upgraded_text.encode("utf-8")


def compute_upgrade_delta(original_score: float, kw_analysis: dict, sim: dict) -> dict:
    """Estimate expected score improvement after upgrade."""
    missing_tech  = len(kw_analysis["missing"]["technical"])
    missing_soft  = len(kw_analysis["missing"]["soft"])
    total_jd_tech = len(kw_analysis["jd_skills"]["technical"])
    total_jd_soft = len(kw_analysis["jd_skills"]["soft"])

    # Estimate new technical score after adding all missing
    new_tech_score = 1.0 if total_jd_tech == 0 else min(1.0,
        (len(kw_analysis["matched"]["technical"]) + min(missing_tech, 8)) / max(total_jd_tech, 1)
    )
    new_soft_score = 1.0 if total_jd_soft == 0 else min(1.0,
        (len(kw_analysis["matched"]["soft"]) + min(missing_soft, 3)) / max(total_jd_soft, 1)
    )

    # Semantic bump from rewriting summary (~+0.1)
    new_sem_score = min(1.0, sim["overall_score"] + 0.10)

    from scorer.ats_scorer import WEIGHTS, get_grade
    delta_tech = (new_tech_score - (len(kw_analysis["matched"]["technical"]) / max(total_jd_tech, 1))) * WEIGHTS["technical"] * 100
    delta_soft = (new_soft_score - (len(kw_analysis["matched"]["soft"]) / max(total_jd_soft, 1))) * WEIGHTS["soft"] * 100
    delta_sem  = 0.10 * WEIGHTS["semantic"] * 100

    projected = min(99.0, original_score + delta_tech + delta_soft + delta_sem)
    grade, label, color = get_grade(projected)

    return {
        "projected_score": round(projected, 1),
        "improvement":     round(projected - original_score, 1),
        "grade": grade, "label": label, "color": color,
    }
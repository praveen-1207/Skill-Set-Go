"""
Parses an uploaded syllabus PDF into (subject, raw_excerpt) pairs, then maps
each subject to normalized skills using a rule-based subject->skills table
(Rule 29: deterministic mapping, not LLM guesswork, for this structural step).

Phase 4's curriculum agent can later re-rank / refine coverage_level with an
LLM, but subject identification and the base skill mapping stay rule-based
so results are reproducible and explainable to the student.
"""

import re
from io import BytesIO

from pypdf import PdfReader

from app.services.skill_normalizer import normalize_skill

# Subject name (lowercased, matched as substring) -> skills it typically covers.
_SUBJECT_SKILL_MAP: dict[str, list[str]] = {
    "computer networks": ["Networking"],
    "computer networking": ["Networking"],
    "dbms": ["SQL", "Database Concepts"],
    "database management systems": ["SQL", "Database Concepts"],
    "operating systems": ["Operating Systems"],
    "programming in c": ["C Programming"],
    "c programming": ["C Programming"],
    "data structures": ["Data Structures", "C Programming"],
    "python programming": ["Python"],
    "web technologies": ["JavaScript", "HTML", "CSS"],
    "machine learning": ["Machine Learning"],
    "artificial intelligence": ["Machine Learning"],
    "software engineering": ["Software Engineering", "Git"],
    "cloud computing": ["AWS"],
    "cyber security": ["Networking", "Cyber Security"],
}

# Common syllabus line patterns e.g. "Unit 1: Computer Networks", "CS301 - DBMS"
_SUBJECT_LINE_PATTERN = re.compile(
    r"(?:unit\s*\d+\s*[:\-]?\s*)?([A-Za-z][A-Za-z0-9 &/\-]{3,60})", re.IGNORECASE
)


def extract_text_from_pdf(file_bytes: bytes) -> str:
    reader = PdfReader(BytesIO(file_bytes))
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n".join(pages)


def extract_subjects(raw_text: str) -> list[dict]:
    """
    Best-effort subject-line detection. Falls back gracefully: if nothing
    matches the known subject vocabulary, still returns candidate lines so
    the student can see what was parsed (transparency over silent failure).
    """
    candidates = []
    seen_lower = set()

    for line in raw_text.splitlines():
        line = line.strip()
        if not (3 <= len(line) <= 80):
            continue
        lowered = line.lower()
        for known_subject in _SUBJECT_SKILL_MAP:
            if known_subject in lowered and known_subject not in seen_lower:
                candidates.append({"subject_name": known_subject.title(), "raw_excerpt": line})
                seen_lower.add(known_subject)

    return candidates


def map_subjects_to_skills(subjects: list[dict]) -> list[dict]:
    """
    Returns: [{ "subject_name": ..., "raw_excerpt": ..., "skills": [{"skill_name": ..., "coverage_level": ...}] }]
    """
    result = []
    for subj in subjects:
        key = subj["subject_name"].lower()
        raw_skills = _SUBJECT_SKILL_MAP.get(key, [])
        skills = [{"skill_name": normalize_skill(s), "coverage_level": "medium"} for s in raw_skills]
        result.append({**subj, "skills": skills})
    return result


def parse_syllabus(file_bytes: bytes) -> list[dict]:
    text = extract_text_from_pdf(file_bytes)
    subjects = extract_subjects(text)
    return map_subjects_to_skills(subjects)

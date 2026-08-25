"""
Rule-based structured extraction from raw resume text: skills, projects,
certifications, experience, education. Deterministic (Rule 29) — the
Resume & Skill Evidence Analyzer agent (Phase 5, LLM layer) refines
proficiency/evidence-strength judgments on top of this, but section
detection and entity splitting stay in code so results are reproducible.
"""

import re

from app.services.skill_normalizer import normalize_skill, dedupe_and_normalize
from app.services.skill_extractor import _SKILL_VOCAB

_SECTION_HEADERS = {
    "skills": ["skills", "technical skills", "technologies"],
    "projects": ["projects", "academic projects", "personal projects"],
    "certifications": ["certifications", "certificates", "licenses"],
    "experience": ["experience", "work experience", "internships", "internship experience"],
    "education": ["education", "academic background"],
}


def _split_into_sections(raw_text: str) -> dict[str, str]:
    lines = raw_text.splitlines()
    sections: dict[str, list[str]] = {key: [] for key in _SECTION_HEADERS}
    current_section: str | None = None

    header_lookup = {alias: key for key, aliases in _SECTION_HEADERS.items() for alias in aliases}

    for line in lines:
        stripped = line.strip()
        lowered = stripped.lower().rstrip(":")
        if lowered in header_lookup and len(stripped) < 40:
            current_section = header_lookup[lowered]
            continue
        if current_section:
            sections[current_section].append(line)

    return {k: "\n".join(v).strip() for k, v in sections.items()}


def _extract_skills_from_text(text: str) -> list[str]:
    if not text:
        return []
    raw = re.split(r"[,\n•·|/]", text)
    candidates = [c.strip() for c in raw if 2 <= len(c.strip()) <= 40]
    return dedupe_and_normalize(candidates)


def _find_known_skills_in_text(text: str) -> list[str]:
    lowered = text.lower()
    found = []
    for term in _SKILL_VOCAB:
        if re.search(r"\b" + re.escape(term) + r"\b", lowered):
            found.append(normalize_skill(term))
    return list(dict.fromkeys(found))


def _extract_projects(text: str) -> list[dict]:
    if not text:
        return []
    blocks = [b.strip() for b in re.split(r"\n\s*\n|\n(?=[•\-\*])", text) if b.strip()]
    projects = []
    for block in blocks:
        lines = [l.strip("•-* \t") for l in block.splitlines() if l.strip()]
        if not lines:
            continue
        name = lines[0][:100]
        description = " ".join(lines[1:]) if len(lines) > 1 else lines[0]
        technologies = _find_known_skills_in_text(block)
        projects.append({
            "name": name,
            "technologies": technologies,
            "description": description[:500],
        })
    return projects[:20]


def _extract_certifications(text: str) -> list[dict]:
    if not text:
        return []
    lines = [l.strip("•-* \t") for l in text.splitlines() if l.strip()]
    certs = []
    for line in lines:
        parts = re.split(r"\s[-–]\s|,\s", line, maxsplit=1)
        name = parts[0].strip()
        provider = parts[1].strip() if len(parts) > 1 else None
        related_skills = _find_known_skills_in_text(line)
        if name:
            certs.append({"name": name[:150], "provider": provider, "related_skills": related_skills})
    return certs[:20]


def _extract_experience(text: str) -> list[dict]:
    if not text:
        return []
    blocks = [b.strip() for b in re.split(r"\n\s*\n|\n(?=[•\-\*])", text) if b.strip()]
    experience = []
    for block in blocks:
        lines = [l.strip("•-* \t") for l in block.splitlines() if l.strip()]
        if not lines:
            continue
        header = lines[0]
        match = re.match(r"(.+?)\s+(?:at|@|-)\s+(.+)", header) or re.match(r"(.+?),\s*(.+)", header)
        role = match.group(1).strip() if match else header
        organization = match.group(2).strip() if match else None
        technologies = _find_known_skills_in_text(block)
        experience.append({
            "role": role[:150],
            "organization": organization[:150] if organization else None,
            "technologies": technologies,
            "duration": None,
        })
    return experience[:20]


def _extract_education(text: str) -> list[str]:
    if not text:
        return []
    return [l.strip("•-* \t") for l in text.splitlines() if l.strip()][:10]


def extract_resume_structure(raw_text: str) -> dict:
    sections = _split_into_sections(raw_text)

    listed_skills = _extract_skills_from_text(sections["skills"])
    projects = _extract_projects(sections["projects"])
    certifications = _extract_certifications(sections["certifications"])
    experience = _extract_experience(sections["experience"])
    education = _extract_education(sections["education"])

    implied_skills = set()
    for p in projects:
        implied_skills.update(p["technologies"])
    for e in experience:
        implied_skills.update(e["technologies"])

    all_skill_names = dedupe_and_normalize(listed_skills + list(implied_skills))

    return {
        "skills": [{"name": s, "claimed_level": None} for s in all_skill_names],
        "projects": projects,
        "certifications": certifications,
        "experience": experience,
        "education": education,
    }

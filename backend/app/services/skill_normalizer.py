"""
Skill name normalization.

Deterministic, rule-based normalization (Rule 29: hallucination control —
business-critical logic lives in code, not the LLM). Both the industry
scraper and the curriculum extractor call this so "Postgres" / "PostgreSQL
Database" / "AWS" / "Amazon Web Services" always collapse to one canonical
name before being stored or compared.
"""

import re

# canonical_name -> set of known aliases (lowercased, punctuation-stripped)
_CANONICAL_SKILLS: dict[str, set[str]] = {
    "PostgreSQL": {"postgres", "postgresql", "postgresql database", "psql"},
    "AWS": {"aws", "amazon web services"},
    "Python": {"python", "python3", "python 3"},
    "JavaScript": {"javascript", "js", "ecmascript"},
    "TypeScript": {"typescript", "ts"},
    "React": {"react", "reactjs", "react.js"},
    "Docker": {"docker", "containerization"},
    "Kubernetes": {"kubernetes", "k8s"},
    "REST APIs": {"rest api", "rest apis", "restful api", "restful apis", "rest"},
    "FastAPI": {"fastapi", "fast api"},
    "SQL": {"sql", "structured query language"},
    "Git": {"git", "github", "version control"},
    "Machine Learning": {"machine learning", "ml"},
    "Deep Learning": {"deep learning", "dl"},
    "Natural Language Processing": {"nlp", "natural language processing"},
    "Computer Vision": {"computer vision", "cv"},
    "CI/CD": {"ci/cd", "continuous integration", "continuous deployment", "cicd"},
    "Networking": {"networking", "computer networks", "computer networking"},
    "Database Concepts": {"dbms", "database management systems", "database concepts"},
    "Operating Systems": {"operating systems", "os fundamentals", "os"},
    "C Programming": {"c programming", "programming in c", "c language"},
}

_ALIAS_LOOKUP: dict[str, str] = {
    alias: canon for canon, aliases in _CANONICAL_SKILLS.items() for alias in aliases
}


def _clean(raw: str) -> str:
    text = raw.strip().lower()
    text = re.sub(r"[^a-z0-9\s/\.\+#]", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def normalize_skill(raw: str) -> str:
    """Return the canonical skill name for a raw extracted string.

    Falls back to a title-cased version of the cleaned input when no known
    alias matches, so unrecognized-but-valid skills aren't dropped.
    """
    cleaned = _clean(raw)
    if cleaned in _ALIAS_LOOKUP:
        return _ALIAS_LOOKUP[cleaned]
    return cleaned.title() if cleaned else raw.strip()


def dedupe_and_normalize(raw_skills: list[str]) -> list[str]:
    seen = []
    for s in raw_skills:
        norm = normalize_skill(s)
        if norm not in seen:
            seen.append(norm)
    return seen

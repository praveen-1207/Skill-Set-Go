"""
Extracts a normalized industry skill profile from raw job posting text.

Phase 2 uses a deterministic keyword-frequency approach (no LLM yet) so the
pipeline is testable and free to run. Phase 4's `agents/industry_agent.py`
will wrap this with an LLM for nuance (e.g. distinguishing "nice to have"
vs "required"), but the normalization + importance-scoring contract stays
identical so nothing downstream has to change.
"""

import re
from collections import Counter

from app.services.skill_normalizer import normalize_skill

# Known skill vocabulary we scan for in free text. Extend this list as new
# skills come up — deliberately explicit rather than NLP-guessed, per the
# hallucination-control principle.
_SKILL_VOCAB = [
    "python", "java", "javascript", "typescript", "react", "node.js", "fastapi",
    "django", "flask", "sql", "postgresql", "postgres", "mysql", "mongodb",
    "docker", "kubernetes", "aws", "azure", "gcp", "git", "github", "ci/cd",
    "rest api", "rest apis", "graphql", "machine learning", "deep learning",
    "nlp", "computer vision", "numpy", "pandas", "scikit-learn", "tensorflow",
    "pytorch", "html", "css", "tailwind", "linux", "networking", "dbms",
    "operating systems", "c programming", "c++", "testing", "unit testing",
]


def extract_skill_profile(job_texts: list[str]) -> list[dict]:
    """
    Returns: [{ "name": "Python", "importance": 0.95, "source_count": 3 }, ...]
    importance = (# postings mentioning the skill) / (# postings), clipped to [0.05, 1.0]
    """
    if not job_texts:
        return []

    total_postings = len(job_texts)
    mention_counts: Counter[str] = Counter()

    for text in job_texts:
        lowered = text.lower()
        seen_in_this_posting = set()
        for term in _SKILL_VOCAB:
            pattern = r"\b" + re.escape(term) + r"\b"
            if re.search(pattern, lowered):
                canon = normalize_skill(term)
                seen_in_this_posting.add(canon)
        for canon in seen_in_this_posting:
            mention_counts[canon] += 1

    profile = []
    for skill, count in mention_counts.items():
        importance = round(min(1.0, max(0.05, count / total_postings)), 2)
        profile.append({"name": skill, "importance": importance, "source_count": count})

    profile.sort(key=lambda s: s["importance"], reverse=True)
    return profile

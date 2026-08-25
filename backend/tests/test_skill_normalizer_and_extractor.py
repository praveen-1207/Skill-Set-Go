from app.services.skill_normalizer import normalize_skill, dedupe_and_normalize
from app.services.skill_extractor import extract_skill_profile


def test_normalize_skill_aliases():
    assert normalize_skill("Postgres") == "PostgreSQL"
    assert normalize_skill("PostgreSQL Database") == "PostgreSQL"
    assert normalize_skill("Amazon Web Services") == "AWS"
    assert normalize_skill("aws") == "AWS"


def test_normalize_skill_unknown_term_title_cased():
    assert normalize_skill("blockchain") == "Blockchain"


def test_dedupe_and_normalize_collapses_aliases():
    result = dedupe_and_normalize(["Postgres", "PostgreSQL Database", "AWS", "Amazon Web Services"])
    assert result == ["PostgreSQL", "AWS"]


def test_extract_skill_profile_basic():
    texts = [
        "We need Python, Docker, and REST APIs experience.",
        "Python and SQL required. Docker is a plus.",
    ]
    profile = extract_skill_profile(texts)
    names = {s["name"] for s in profile}
    assert "Python" in names
    assert "Docker" in names
    # Python appears in both postings -> higher importance than Docker (also both, tie ok)
    python_entry = next(s for s in profile if s["name"] == "Python")
    assert python_entry["importance"] == 1.0
    assert python_entry["source_count"] == 2


def test_extract_skill_profile_empty_input():
    assert extract_skill_profile([]) == []

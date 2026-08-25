from app.services.resume_extractor import extract_resume_structure
from app.services.skill_evidence_service import build_skill_evidence_map, derive_proficiency, flag_unsupported_claims

SAMPLE_RESUME = """
SKILLS
Python, JavaScript, Kubernetes, SQL

PROJECTS
E-commerce API
Built a REST API using Python and FastAPI with PostgreSQL as the database, containerized with Docker.

CERTIFICATIONS
AWS Certified Cloud Practitioner - Amazon

EXPERIENCE
Backend Intern at TechCorp
Worked with Python, Docker, and Git to build internal tools.

EDUCATION
B.Tech Computer Science, XYZ University, 2026
"""


def test_extract_resume_structure_finds_all_sections():
    structure = extract_resume_structure(SAMPLE_RESUME)
    skill_names = {s["name"] for s in structure["skills"]}
    assert "Python" in skill_names
    assert len(structure["projects"]) == 1
    assert len(structure["certifications"]) == 1
    assert len(structure["experience"]) == 1
    assert len(structure["education"]) == 1


def test_project_technologies_detected():
    structure = extract_resume_structure(SAMPLE_RESUME)
    project = structure["projects"][0]
    assert "Python" in project["technologies"]
    assert "Docker" in project["technologies"]


def test_evidence_backed_proficiency_not_simple_keyword_match():
    """Rule 13: a skill demonstrated in project + experience should rank
    higher than a skill only appearing in the flat skills list."""
    structure = extract_resume_structure(SAMPLE_RESUME)
    evidence_map = build_skill_evidence_map(structure)

    python_proficiency, _ = derive_proficiency(evidence_map["Python"])
    javascript_proficiency, _ = derive_proficiency(evidence_map.get("JavaScript", []))

    assert python_proficiency in ("intermediate", "advanced")
    assert javascript_proficiency == "beginner"


def test_unsupported_claims_flagged():
    structure = extract_resume_structure(SAMPLE_RESUME)
    evidence_map = build_skill_evidence_map(structure)
    flags = flag_unsupported_claims(structure, evidence_map)
    flagged_skills = {f["skill"] for f in flags}
    assert "JavaScript" in flagged_skills  # listed but never demonstrated
    assert "Python" not in flagged_skills  # has project + experience evidence

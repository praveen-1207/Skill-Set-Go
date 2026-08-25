"""
Turns raw resume extraction into evidence-backed skill proficiency.

Core principle (Rule 13): a skill mentioned once in a skills list is NOT
the same as a skill demonstrated in a project or job experience. This
module counts evidence sources per skill and derives proficiency
deterministically — never trusts "skill was listed" as proof of mastery.
"""

PROFICIENCY_BY_EVIDENCE_COUNT = {
    0: "beginner",
    1: "basic",
    2: "intermediate",
    3: "advanced",
}

CONFIDENCE_BY_EVIDENCE_COUNT = {0: 0.3, 1: 0.5, 2: 0.7, 3: 0.9}


def build_skill_evidence_map(resume_structure: dict) -> dict[str, list[dict]]:
    """
    Returns { skill_name: [ { source_type, description, strength }, ... ] }
    covering every skill mentioned anywhere in the resume.
    """
    evidence_map: dict[str, list[dict]] = {}

    def add(skill_name: str, source_type: str, description: str, strength: str):
        evidence_map.setdefault(skill_name, []).append({
            "source_type": source_type,
            "description": description[:300],
            "strength": strength,
        })

    listed_names = {s["name"] for s in resume_structure.get("skills", [])}
    for name in listed_names:
        evidence_map.setdefault(name, [])

    for project in resume_structure.get("projects", []):
        for tech in project.get("technologies", []):
            add(tech, "resume_project", f"Used in project: {project.get('name', 'Unnamed project')}", "moderate")

    for exp in resume_structure.get("experience", []):
        for tech in exp.get("technologies", []):
            role = exp.get("role") or "a role"
            org = f" at {exp['organization']}" if exp.get("organization") else ""
            add(tech, "resume_experience", f"Used as {role}{org}", "strong")

    for cert in resume_structure.get("certifications", []):
        for skill in cert.get("related_skills", []):
            add(skill, "certification", f"Certified: {cert.get('name', 'Unnamed certification')}", "moderate")

    return evidence_map


def derive_proficiency(evidence_list: list[dict]) -> tuple[str, float]:
    count = min(len(evidence_list), 3)
    return PROFICIENCY_BY_EVIDENCE_COUNT[count], CONFIDENCE_BY_EVIDENCE_COUNT[count]


def flag_unsupported_claims(resume_structure: dict, evidence_map: dict[str, list[dict]]) -> list[dict]:
    """
    Rule 13 example: a skill claimed but with weak/no evidence gets flagged
    (e.g. "Python is present, but advanced-level evidence is weak").
    """
    flags = []
    for skill in resume_structure.get("skills", []):
        name = skill["name"]
        evidence = evidence_map.get(name, [])
        if len(evidence) == 0:
            flags.append({
                "skill": name,
                "message": f"{name} is listed but has no supporting project, experience, or certification evidence.",
            })
    return flags

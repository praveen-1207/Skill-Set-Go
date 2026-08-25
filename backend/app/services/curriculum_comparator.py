"""
Deterministic comparison: curriculum skills vs industry-required skills.
This is the "business-critical calculation" the spec says must live in
backend code, not the LLM (Rule 29/30).
"""


def compare_curriculum_to_industry(curriculum_skills: list[str], industry_profile: list[dict]) -> dict:
    """
    industry_profile: [{ "name": ..., "importance": 0.0-1.0 }, ...]
    Returns covered / partially_covered / missing + an alignment percentage
    weighted by industry importance (not a flat skill count), so a missing
    high-importance skill hurts alignment more than a missing minor one.
    """
    curriculum_set = {s.lower() for s in curriculum_skills}

    covered, partially_covered, missing = [], [], []
    weighted_covered = 0.0
    total_weight = 0.0

    for skill in industry_profile:
        name = skill["name"]
        importance = skill["importance"]
        total_weight += importance

        if name.lower() in curriculum_set:
            covered.append(name)
            weighted_covered += importance
        else:
            missing.append(name)

    alignment_percent = round((weighted_covered / total_weight) * 100, 1) if total_weight > 0 else 0.0

    return {
        "alignment_percent": alignment_percent,
        "covered_skills": covered,
        "partially_covered_skills": partially_covered,  # reserved for Phase 4 nuance (e.g. "taught briefly")
        "missing_skills": missing,
    }

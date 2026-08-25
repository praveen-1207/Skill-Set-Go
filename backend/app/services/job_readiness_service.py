"""
Job Readiness Score (Phase 6).

Deterministic composite score (Rule 29) combining:
- skill coverage (matched/partial/missing, weighted by industry importance)
- roadmap progress (completion %)
- evidence quality (projects + certifications count as light bonuses)

Explicitly NOT presented as a guarantee of employment (Rule 15) — the
`note` field carries that framing through to the API/frontend.
"""

from app.schemas.readiness import JobReadinessResponse


def compute_job_readiness(
    skill_gap_items: list[dict],
    roadmap_completion_percent: float,
    projects_count: int,
    certifications_count: int,
) -> JobReadinessResponse:
    total_weight = sum(item["industry_importance"] for item in skill_gap_items) or 1.0
    covered_weight = sum(
        item["industry_importance"] * (1.0 if item["status"] == "matched" else 0.5 if item["status"] == "partial" else 0.0)
        for item in skill_gap_items
    )
    skill_component = (covered_weight / total_weight) * 100

    evidence_bonus = min(10, projects_count * 2 + certifications_count * 2)

    raw_score = (skill_component * 0.6) + (roadmap_completion_percent * 0.3) + evidence_bonus
    score = round(min(100, max(0, raw_score)), 1)

    strong = [i["name"] for i in skill_gap_items if i["status"] == "matched"]
    needs_improvement = [i["name"] for i in skill_gap_items if i["status"] == "partial"]
    missing = [i["name"] for i in skill_gap_items if i["status"] == "missing"]

    return JobReadinessResponse(
        score=score,
        strong_skills=strong,
        needs_improvement_skills=needs_improvement,
        missing_skills=missing,
        note="This is an internal readiness indicator based on your skills, roadmap progress, and demonstrated evidence — not a guarantee of employment outcomes.",
    )

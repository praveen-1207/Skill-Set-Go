"""
Agent 2 — Student Skill-Gap Analyzer.

Responsibility (per AGENTS.md): compare student skills vs industry-required
skills, determine matched/partial/missing/weak + gap score + priority.

IMPORTANT — Phase 5 update: real "verified student skills" now come from
resume + skill-evidence analysis (`verified_skill_confidence` param,
sourced from `resume_persistence.get_verified_skill_confidence`). If a
skill has resume evidence, that takes priority over the Phase 4 curriculum
coverage proxy, which is now only a fallback for skills the resume doesn't
mention (or when no resume has been uploaded yet). The `source` field in
the response tells you which mode was used.

Deterministic gap score (Rule 29 — business math in code, not the LLM):
  gap_score = industry_importance * (1 - proficiency_estimate)
"""

from app.schemas.agent_outputs import SkillGapAgentOutput, SkillGapItem


def _priority_from_gap(gap_score: float) -> str:
    if gap_score >= 0.6:
        return "critical"
    if gap_score >= 0.4:
        return "high"
    if gap_score >= 0.15:
        return "medium"
    return "low"


def run_skill_gap_agent(
    target_role: str,
    industry_skills: list[dict],
    curriculum_skill_coverage: dict[str, str],
    verified_skill_confidence: dict[str, float] | None = None,
) -> SkillGapAgentOutput:
    """
    industry_skills: [{ "name": ..., "importance": 0..1 }, ...]
    curriculum_skill_coverage: { skill_name_lower: "low"|"medium"|"high" } — Phase 4 proxy
    verified_skill_confidence: { skill_name_lower: 0..1 } — Phase 5 resume-evidence-backed,
      takes priority over curriculum_skill_coverage when present for a given skill.
    """
    verified_skill_confidence = verified_skill_confidence or {}
    items = []
    matched, partial, missing = [], [], []
    used_verified_evidence = False

    for skill in industry_skills:
        name = skill["name"]
        name_lower = name.lower()

        if name_lower in verified_skill_confidence:
            used_verified_evidence = True
            proficiency = verified_skill_confidence[name_lower]
            if proficiency >= 0.7:
                status = "matched"
                matched.append(name)
            elif proficiency >= 0.4:
                status = "partial"
                partial.append(name)
            else:
                status = "missing"
                missing.append(name)
        else:
            coverage = curriculum_skill_coverage.get(name_lower)
            if coverage in ("medium", "high"):
                status, proficiency = "matched", 1.0
                matched.append(name)
            elif coverage == "low":
                status, proficiency = "partial", 0.5
                partial.append(name)
            else:
                status, proficiency = "missing", 0.0
                missing.append(name)

        gap_score = round(skill["importance"] * (1 - proficiency), 3)
        items.append(SkillGapItem(
            name=name,
            status=status,
            industry_importance=skill["importance"],
            gap_score=gap_score,
            priority=_priority_from_gap(gap_score),
        ))

    items.sort(key=lambda i: i.gap_score, reverse=True)

    if used_verified_evidence:
        note = "Based on evidence-verified skills from your uploaded resume, falling back to curriculum coverage for skills not covered by your resume."
        source = "resume_evidence_verified"
    else:
        note = (
            "Based on curriculum coverage as a proxy for known skills — upload a resume "
            "for evidence-verified proficiency."
        )
        source = "deterministic_curriculum_proxy"

    return SkillGapAgentOutput(
        target_role=target_role,
        matched_skills=matched,
        partial_skills=partial,
        missing_skills=missing,
        items=items,
        note=note,
        source=source,
    )

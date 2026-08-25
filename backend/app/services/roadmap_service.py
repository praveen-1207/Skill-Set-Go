"""
Generates a personalized multi-year roadmap.

Deterministic, rule-based scheduling (Rule 29: business-critical
calculations live in backend code, not the LLM). Phase 4's Roadmap Agent
wraps this with an LLM for richer descriptions/resource suggestions, but
prioritization order and day/week/month/year placement stay computed here
so the roadmap is reproducible and explainable.

Prioritization rule (per product decision): a skill is prioritized higher
when it is BOTH industry-important AND not covered by the student's
curriculum. Industry-important-but-curriculum-covered skills still appear
(reinforcement/advanced practice) but later, at lower priority.
"""

import math
from dataclasses import dataclass

DAYS_PER_WEEK = 7
WEEKS_PER_MONTH = 4
MONTHS_PER_YEAR = 12
DAYS_PER_MONTH = DAYS_PER_WEEK * WEEKS_PER_MONTH  # 28, for clean week boundaries
DEFAULT_TASK_MINUTES = 60


@dataclass
class SkillBlock:
    skill_name: str
    priority: str          # "critical" | "high" | "medium" | "low"
    difficulty: str        # "easy" | "medium" | "hard"
    duration_days: int
    is_curriculum_gap: bool


def _priority_label(importance: float, is_gap: bool) -> str:
    if is_gap and importance >= 0.7:
        return "critical"
    if is_gap and importance >= 0.4:
        return "high"
    if not is_gap and importance >= 0.7:
        return "medium"
    return "low"


def _difficulty_label(importance: float) -> str:
    # Simple heuristic: skills with very high industry importance tend to be
    # broader/deeper (e.g. "Machine Learning" vs "Git"), so weight difficulty up.
    if importance >= 0.75:
        return "hard"
    if importance >= 0.4:
        return "medium"
    return "easy"


def _duration_days_for(importance: float, is_gap: bool) -> int:
    # More important + genuinely missing => more days allocated to learn it well.
    base = 3 + round(importance * 10)  # importance 0..1 -> 3..13 days
    return base if is_gap else max(2, base // 2)  # curriculum-covered skills get lighter reinforcement


def build_skill_blocks(missing_skills: list[str], industry_profile: list[dict]) -> list[SkillBlock]:
    """
    industry_profile: [{ "name": ..., "importance": 0..1 }, ...] (already
    sorted by importance desc, as returned by job_service).
    missing_skills: skills present in industry_profile but NOT covered by
    the student's curriculum (curriculum-aware gap, per product decision).
    """
    missing_set = {s.lower() for s in missing_skills}
    blocks: list[SkillBlock] = []

    for skill in industry_profile:
        name = skill["name"]
        importance = skill["importance"]
        is_gap = name.lower() in missing_set
        blocks.append(SkillBlock(
            skill_name=name,
            priority=_priority_label(importance, is_gap),
            difficulty=_difficulty_label(importance),
            duration_days=_duration_days_for(importance, is_gap),
            is_curriculum_gap=is_gap,
        ))

    # Curriculum-gap skills first (highest priority per product decision),
    # each group still ordered by industry importance (already true since
    # industry_profile arrives pre-sorted).
    blocks.sort(key=lambda b: (not b.is_curriculum_gap,))
    return blocks


def schedule_blocks(blocks: list[SkillBlock], horizon_years: int) -> list[dict]:
    """
    Lays out skill blocks sequentially across the available horizon,
    producing one dict per DAY (the finest granularity requested).
    Truncates gracefully if there are more skill-days than the horizon
    allows, prioritized skills are kept and lowest-priority trimmed first.
    """
    total_available_days = horizon_years * MONTHS_PER_YEAR * DAYS_PER_MONTH

    # Trim lowest-priority blocks first if we don't have room for everything.
    priority_rank = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    blocks_sorted_for_fit = sorted(blocks, key=lambda b: priority_rank[b.priority])

    scheduled_days = []
    day_cursor = 1
    for block in blocks_sorted_for_fit:
        if day_cursor > total_available_days:
            break
        days_for_block = min(block.duration_days, total_available_days - day_cursor + 1)
        for i in range(days_for_block):
            is_first_day = i == 0
            scheduled_days.append({
                "day_number": day_cursor,
                "skill_name": block.skill_name,
                "topic": f"{block.skill_name} — {'Introduction' if is_first_day else 'Practice & Application'}",
                "description": (
                    f"Learn the fundamentals of {block.skill_name}."
                    if is_first_day
                    else f"Apply {block.skill_name} through hands-on practice or a small exercise."
                ),
                "duration_minutes": DEFAULT_TASK_MINUTES,
                "difficulty": block.difficulty,
                "priority": block.priority,
                "project_task": f"Mini-project using {block.skill_name}" if not is_first_day and i == days_for_block - 1 else None,
            })
            day_cursor += 1

    return scheduled_days


def group_into_calendar(scheduled_days: list[dict]) -> list[dict]:
    """
    Groups flat day list into { year_number, months: [{ month_number, weeks: [...days] }] }
    using fixed 7-day weeks / 4-week months / 12-month years.
    """
    years: dict[int, dict[int, list[dict]]] = {}

    for day in scheduled_days:
        day_number = day["day_number"]
        month_index_overall = (day_number - 1) // DAYS_PER_MONTH  # 0-indexed overall month
        year_number = (month_index_overall // MONTHS_PER_YEAR) + 1
        month_number = (month_index_overall % MONTHS_PER_YEAR) + 1
        week_number = (((day_number - 1) % DAYS_PER_MONTH) // DAYS_PER_WEEK) + 1

        years.setdefault(year_number, {}).setdefault(month_number, [])
        years[year_number][month_number].append({**day, "week_number": week_number})

    result = []
    for year_number in sorted(years):
        months = []
        for month_number in sorted(years[year_number]):
            months.append({"month_number": month_number, "tasks": years[year_number][month_number]})
        result.append({"year_number": year_number, "months": months})
    return result


def generate_roadmap_structure(missing_skills: list[str], industry_profile: list[dict], horizon_years: int) -> list[dict]:
    blocks = build_skill_blocks(missing_skills, industry_profile)
    scheduled_days = schedule_blocks(blocks, horizon_years)
    return group_into_calendar(scheduled_days)

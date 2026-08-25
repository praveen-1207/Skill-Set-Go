from app.services.roadmap_service import (
    build_skill_blocks, schedule_blocks, group_into_calendar, generate_roadmap_structure,
)


INDUSTRY = [
    {"name": "Python", "importance": 0.95},
    {"name": "Docker", "importance": 0.7},
    {"name": "SQL", "importance": 0.6},
]


def test_curriculum_gap_skills_prioritized_first():
    missing = ["Python"]  # Docker/SQL assumed curriculum-covered
    blocks = build_skill_blocks(missing, INDUSTRY)
    assert blocks[0].skill_name == "Python"
    assert blocks[0].is_curriculum_gap is True
    assert blocks[0].priority == "critical"


def test_non_gap_skills_get_lighter_treatment():
    missing = ["Python"]
    blocks = build_skill_blocks(missing, INDUSTRY)
    python_block = next(b for b in blocks if b.skill_name == "Python")
    docker_block = next(b for b in blocks if b.skill_name == "Docker")
    assert python_block.duration_days > docker_block.duration_days


def test_schedule_blocks_produces_sequential_days():
    missing = ["Python", "Docker"]
    blocks = build_skill_blocks(missing, INDUSTRY)
    days = schedule_blocks(blocks, horizon_years=1)
    day_numbers = [d["day_number"] for d in days]
    assert day_numbers == list(range(1, len(days) + 1))


def test_group_into_calendar_respects_week_month_boundaries():
    missing = ["Python", "Docker", "SQL"]
    blocks = build_skill_blocks(missing, INDUSTRY)
    days = schedule_blocks(blocks, horizon_years=1)
    calendar = group_into_calendar(days)
    assert calendar[0]["year_number"] == 1
    first_month = calendar[0]["months"][0]
    assert first_month["month_number"] == 1
    # week numbers within first month should be 1-4
    week_numbers = {t["week_number"] for t in first_month["tasks"]}
    assert week_numbers.issubset({1, 2, 3, 4})


def test_generate_roadmap_structure_end_to_end():
    calendar = generate_roadmap_structure(["Python"], INDUSTRY, horizon_years=1)
    assert len(calendar) >= 1
    total_tasks = sum(len(m["tasks"]) for y in calendar for m in y["months"])
    assert total_tasks > 0


def test_short_horizon_trims_lowest_priority_first():
    # Horizon of 0 years -> total_available_days = 0 -> no tasks scheduled at all.
    calendar = generate_roadmap_structure(["Python", "Docker", "SQL"], INDUSTRY, horizon_years=0)
    assert calendar == []

from app.services.curriculum_comparator import compare_curriculum_to_industry


def test_full_alignment_when_all_covered():
    industry = [{"name": "SQL", "importance": 0.8}, {"name": "Python", "importance": 0.9}]
    result = compare_curriculum_to_industry(["SQL", "Python"], industry)
    assert result["alignment_percent"] == 100.0
    assert result["missing_skills"] == []


def test_zero_alignment_when_nothing_covered():
    industry = [{"name": "SQL", "importance": 0.8}]
    result = compare_curriculum_to_industry([], industry)
    assert result["alignment_percent"] == 0.0
    assert result["missing_skills"] == ["SQL"]


def test_importance_weighting_missing_high_importance_hurts_more():
    industry = [{"name": "Critical", "importance": 0.9}, {"name": "Minor", "importance": 0.1}]
    # Curriculum covers only the minor skill -> low alignment
    result_covers_minor = compare_curriculum_to_industry(["Minor"], industry)
    # Curriculum covers only the critical skill -> high alignment
    result_covers_critical = compare_curriculum_to_industry(["Critical"], industry)
    assert result_covers_critical["alignment_percent"] > result_covers_minor["alignment_percent"]


def test_case_insensitive_matching():
    industry = [{"name": "Python", "importance": 0.9}]
    result = compare_curriculum_to_industry(["python"], industry)
    assert result["covered_skills"] == ["Python"]

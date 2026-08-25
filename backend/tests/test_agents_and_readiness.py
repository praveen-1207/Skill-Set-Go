from app.agents.skill_gap_agent import run_skill_gap_agent
from app.services.job_readiness_service import compute_job_readiness
from app.services.nudge_service import build_nudge

INDUSTRY = [
    {"name": "Python", "importance": 0.95},
    {"name": "Docker", "importance": 0.7},
    {"name": "AWS", "importance": 0.6},
]


def test_skill_gap_uses_curriculum_proxy_when_no_resume_evidence():
    coverage = {"python": "high", "docker": "low"}
    gap = run_skill_gap_agent("Backend Developer", INDUSTRY, coverage)
    assert gap.source == "deterministic_curriculum_proxy"
    python_item = next(i for i in gap.items if i.name == "Python")
    assert python_item.status == "matched"


def test_resume_evidence_overrides_curriculum_proxy():
    coverage = {"python": "low"}  # would otherwise be "partial"
    verified = {"python": 0.9}   # strong resume evidence
    gap = run_skill_gap_agent("Backend Developer", INDUSTRY, coverage, verified)
    assert gap.source == "resume_evidence_verified"
    python_item = next(i for i in gap.items if i.name == "Python")
    assert python_item.status == "matched"


def test_gap_score_ordering_highest_first():
    gap = run_skill_gap_agent("Backend Developer", INDUSTRY, {})
    scores = [item.gap_score for item in gap.items]
    assert scores == sorted(scores, reverse=True)


def test_job_readiness_perfect_skills_and_progress_scores_high():
    items = [{"name": "Python", "status": "matched", "industry_importance": 0.9, "gap_score": 0, "priority": "low"}]
    result = compute_job_readiness(items, roadmap_completion_percent=100, projects_count=3, certifications_count=2)
    assert result.score >= 90


def test_job_readiness_no_skills_scores_low():
    items = [{"name": "Python", "status": "missing", "industry_importance": 0.9, "gap_score": 0.9, "priority": "critical"}]
    result = compute_job_readiness(items, roadmap_completion_percent=0, projects_count=0, certifications_count=0)
    assert result.score < 20


def test_job_readiness_note_is_not_a_guarantee():
    result = compute_job_readiness([], 0, 0, 0)
    assert "not a guarantee" in result.note.lower()


def test_nudge_none_when_on_track():
    assert build_nudge(0, "Docker Basics") is None


def test_nudge_message_when_behind():
    msg = build_nudge(3, "Docker Basics")
    assert "3 days behind" in msg
    assert "Docker Basics" in msg


def test_nudge_singular_day():
    msg = build_nudge(1, None)
    assert "1 day behind" in msg

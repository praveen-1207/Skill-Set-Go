"""
Agent 3 — Curriculum Alignment Analyzer.

Responsibility (per AGENTS.md): compare college curriculum skills vs
industry skills, determine covered/partially-covered/missing + alignment %
+ key gaps. The deterministic base is Phase 2's `curriculum_comparator`
(importance-weighted alignment %, which stays backend-computed per Rule 29
regardless of LLM availability). The LLM layer's only job is to write a
short, human-readable commentary explaining the result — it never changes
the numbers or the skill classifications.
"""

from app.agents.llm_config import is_llm_configured, get_llm
from app.schemas.agent_outputs import CurriculumAgentOutput
from app.services.curriculum_comparator import compare_curriculum_to_industry


def run_curriculum_agent(curriculum_skills: list[str], industry_profile: list[dict]) -> CurriculumAgentOutput:
    comparison = compare_curriculum_to_industry(curriculum_skills, industry_profile)

    if not is_llm_configured():
        return CurriculumAgentOutput(**comparison, commentary=None, source="deterministic")

    commentary = _generate_commentary(comparison)
    return CurriculumAgentOutput(**comparison, commentary=commentary, source="llm_commentary")


def _generate_commentary(comparison: dict) -> str | None:
    from crewai import Agent, Task, Crew, Process

    llm = get_llm()

    analyst = Agent(
        role="Curriculum Alignment Analyzer",
        goal="Explain a curriculum-vs-industry alignment result to a student in 2-3 encouraging but honest sentences.",
        backstory="A career counselor who helps students understand where their college curriculum leaves gaps versus what employers expect, without being discouraging.",
        llm=llm,
        verbose=False,
    )

    task = Task(
        description=(
            f"Alignment score: {comparison['alignment_percent']}%.\n"
            f"Covered skills: {comparison['covered_skills']}\n"
            f"Missing skills: {comparison['missing_skills']}\n\n"
            "Write a short (2-3 sentence) plain-text commentary for the student. "
            "Do not invent skills not listed above. Do not restate the raw percentage as a guarantee of job prospects."
        ),
        expected_output="2-3 sentences of plain text, no JSON, no markdown.",
        agent=analyst,
    )

    crew = Crew(agents=[analyst], tasks=[task], process=Process.sequential, verbose=False)
    result = str(crew.kickoff()).strip()
    return result or None

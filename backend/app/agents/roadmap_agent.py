"""
Agent 4 — Curriculum / Learning Planner (Roadmap Agent).

Responsibility (per AGENTS.md): take skill gaps + curriculum gaps + target
role + remaining years to produce learning priorities and a roadmap. The
deterministic scheduling (day/week/month/year placement, priority,
duration) is Phase 3's `roadmap_service` and stays backend-computed
(Rule 29). This agent's only job is to write richer per-skill task
descriptions than the Phase 3 templates — it never changes what's
scheduled or when.

Enrichments are matched back to tasks by skill_name; if the LLM output is
malformed or missing a skill, that skill's tasks simply keep their
Phase 3 template description (no failure, no fabrication).
"""

import json

from app.agents.llm_config import is_llm_configured, get_llm
from app.schemas.agent_outputs import RoadmapAgentOutput, RoadmapAgentTaskEnrichment


def run_roadmap_agent(target_role: str, skill_names: list[str], total_tasks: int) -> RoadmapAgentOutput:
    if not is_llm_configured() or not skill_names:
        return RoadmapAgentOutput(target_role=target_role, total_tasks=total_tasks, enrichments=[], source="deterministic")

    return _enrich_with_llm(target_role, skill_names, total_tasks)


def _enrich_with_llm(target_role: str, skill_names: list[str], total_tasks: int) -> RoadmapAgentOutput:
    from crewai import Agent, Task, Crew, Process

    llm = get_llm()

    planner = Agent(
        role="Curriculum / Learning Planner",
        goal=f"Write a one-sentence, actionable 'day 1' learning description for each skill a student targeting '{target_role}' needs to study.",
        backstory="An instructional designer who writes clear, motivating, specific first-day learning objectives.",
        llm=llm,
        verbose=False,
    )

    task = Task(
        description=(
            f"Skills to write descriptions for: {skill_names}\n\n"
            "For each skill, write ONE concise, specific sentence describing what a student "
            "should focus on for their first day learning it, in the context of the target role "
            f"'{target_role}'. Do not invent skills not in the list.\n\n"
            'Respond ONLY with JSON: {"enrichments": [{"skill_name": "...", "enriched_description": "..."}]}'
        ),
        expected_output="A JSON object with an 'enrichments' array, one entry per input skill.",
        agent=planner,
    )

    crew = Crew(agents=[planner], tasks=[task], process=Process.sequential, verbose=False)
    raw_result = str(crew.kickoff())

    try:
        parsed = json.loads(_strip_code_fences(raw_result))
        enrichments = [
            RoadmapAgentTaskEnrichment(skill_name=e["skill_name"], enriched_description=e["enriched_description"])
            for e in parsed["enrichments"]
            if e.get("skill_name") in skill_names  # reject any hallucinated skill not in our input set
        ]
    except (json.JSONDecodeError, KeyError, TypeError):
        return RoadmapAgentOutput(target_role=target_role, total_tasks=total_tasks, enrichments=[], source="deterministic_fallback_llm_parse_error")

    return RoadmapAgentOutput(target_role=target_role, total_tasks=total_tasks, enrichments=enrichments, source="llm_enriched")


def _strip_code_fences(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    return text.strip()

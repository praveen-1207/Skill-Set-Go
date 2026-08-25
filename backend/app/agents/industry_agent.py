"""
Agent 1 — Industry Skill Analyst.

Responsibility (per AGENTS.md): analyze job descriptions, identify common
skills, determine importance, normalize names, produce an industry skill
profile. The deterministic base (fetch + extract + normalize) is Phase 2's
`job_service` / `skill_extractor`. This agent's LLM layer adds one thing
those can't: judging whether a mentioned skill is a hard "must-have" vs a
"nice-to-have" from context — nuance that's hard to get right with pure
keyword frequency.

Falls back to the deterministic profile (all skills marked must_have=True)
if no LLM key is configured, so the product works without one.
"""

import json

from app.agents.llm_config import is_llm_configured, get_llm
from app.schemas.agent_outputs import IndustryAgentOutput, IndustryAgentSkill
from app.services.job_service import get_or_build_industry_profile
from app.services.job_source_adapter import get_default_adapter


def run_industry_agent(role_name: str) -> IndustryAgentOutput:
    base_profile = get_or_build_industry_profile(role_name)
    deterministic_skills = [IndustryAgentSkill(name=s["name"], importance=s["importance"], must_have=True) for s in base_profile["skills"]]

    if not is_llm_configured() or not deterministic_skills:
        return IndustryAgentOutput(role=role_name, skills=deterministic_skills, source="deterministic")

    return _refine_with_llm(role_name, base_profile["skills"])


def _refine_with_llm(role_name: str, skills: list[dict]) -> IndustryAgentOutput:
    from crewai import Agent, Task, Crew, Process

    llm = get_llm()

    analyst = Agent(
        role="Industry Skill Analyst",
        goal="Classify each candidate skill as a strict must-have or a nice-to-have for the given job role, based on typical industry usage.",
        backstory="An experienced technical recruiter who has read thousands of job postings and knows which skills are truly non-negotiable versus commonly-listed-but-flexible.",
        llm=llm,
        verbose=False,
    )

    skills_json = json.dumps(skills)
    task = Task(
        description=(
            f"For the role '{role_name}', here is a candidate skill list with frequency-derived "
            f"importance scores (0-1): {skills_json}\n\n"
            "For each skill, decide true/false whether it is a strict must-have for this role. "
            "Do NOT invent new skills or change the names or importance scores — only add a "
            "must_have boolean per skill.\n\n"
            'Respond ONLY with JSON: {"skills": [{"name": "...", "importance": 0.0, "must_have": true}]}'
        ),
        expected_output="A JSON object with a 'skills' array, one entry per input skill, unchanged names/importance plus a must_have boolean.",
        agent=analyst,
    )

    crew = Crew(agents=[analyst], tasks=[task], process=Process.sequential, verbose=False)
    raw_result = str(crew.kickoff())

    try:
        parsed = json.loads(_strip_code_fences(raw_result))
        llm_skills_by_name = {s["name"]: bool(s.get("must_have", True)) for s in parsed["skills"]}
    except (json.JSONDecodeError, KeyError, TypeError):
        # Malformed LLM output: fall back to deterministic rather than
        # trusting unstructured text (Rule 29).
        return IndustryAgentOutput(
            role=role_name,
            skills=[IndustryAgentSkill(name=s["name"], importance=s["importance"], must_have=True) for s in skills],
            source="deterministic_fallback_llm_parse_error",
        )

    # Names and importance scores are always taken from the deterministic
    # source of truth — the LLM only ever contributes the must_have flag.
    output_skills = [
        IndustryAgentSkill(name=s["name"], importance=s["importance"], must_have=llm_skills_by_name.get(s["name"], True))
        for s in skills
    ]
    return IndustryAgentOutput(role=role_name, skills=output_skills, source="llm_refined")


def _strip_code_fences(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    return text.strip()

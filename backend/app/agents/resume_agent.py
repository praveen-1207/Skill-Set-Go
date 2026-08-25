"""
Agent 5 — Resume & Skill Evidence Analyzer.

Responsibility (per AGENTS.md): extract skills/projects/certifications/
experience from a resume, then determine whether the resume provides
SUFFICIENT EVIDENCE for claimed skills (not simple keyword matching).

The deterministic base — section parsing, evidence counting, proficiency
derivation — is `services/resume_extractor.py` +
`services/skill_evidence_service.py` and stays backend-computed (Rule 29).
This agent's only LLM contribution is writing a short, specific "flag"
message when a claimed skill has weak evidence (e.g. "Python is listed
but only appears in the flat skills section, with no project or
experience demonstrating it").
"""

import json

from app.agents.llm_config import is_llm_configured, get_llm
from app.schemas.agent_outputs import ResumeAgentOutput, ResumeAgentSkillAssessment
from app.services.skill_evidence_service import build_skill_evidence_map, derive_proficiency, flag_unsupported_claims


def run_resume_agent(resume_id: str, resume_structure: dict) -> ResumeAgentOutput:
    evidence_map = build_skill_evidence_map(resume_structure)
    unsupported = flag_unsupported_claims(resume_structure, evidence_map)
    unsupported_names = {f["skill"] for f in unsupported}

    assessments = []
    for skill in resume_structure.get("skills", []):
        name = skill["name"]
        evidence_list = evidence_map.get(name, [])
        proficiency, confidence = derive_proficiency(evidence_list)
        flag = next((f["message"] for f in unsupported if f["skill"] == name), None)
        assessments.append(ResumeAgentSkillAssessment(
            name=name,
            claimed_level=skill.get("claimed_level"),
            evidence_count=len(evidence_list),
            derived_proficiency=proficiency,
            confidence=confidence,
            flag=flag,
        ))

    base_output = ResumeAgentOutput(
        resume_id=resume_id,
        skills=assessments,
        projects_found=len(resume_structure.get("projects", [])),
        certifications_found=len(resume_structure.get("certifications", [])),
        experience_found=len(resume_structure.get("experience", [])),
        unsupported_claims=[f["message"] for f in unsupported],
        source="deterministic",
    )

    if not is_llm_configured() or not unsupported_names:
        return base_output

    return _refine_flags_with_llm(base_output, unsupported_names)


def _refine_flags_with_llm(base_output: ResumeAgentOutput, unsupported_names: set[str]) -> ResumeAgentOutput:
    from crewai import Agent, Task, Crew, Process

    llm = get_llm()

    analyst = Agent(
        role="Resume & Skill Evidence Analyzer",
        goal="Write a specific, one-sentence explanation of why a claimed skill's evidence is weak, without exaggerating or inventing details.",
        backstory="A technical reviewer who reads resumes carefully and gives honest, precise feedback about evidence gaps.",
        llm=llm,
        verbose=False,
    )

    skills_needing_flags = [s.name for s in base_output.skills if s.name in unsupported_names]
    task = Task(
        description=(
            f"These skills were listed on a resume with NO supporting project, experience, or "
            f"certification evidence: {skills_needing_flags}\n\n"
            "For each, write ONE specific sentence explaining the evidence gap to the student. "
            "Do not invent evidence that isn't there. Do not claim the skill is fake — just note "
            "the evidence gap.\n\n"
            'Respond ONLY with JSON: {"flags": [{"name": "...", "message": "..."}]}'
        ),
        expected_output="A JSON object with a 'flags' array, one entry per skill listed.",
        agent=analyst,
    )

    crew = Crew(agents=[analyst], tasks=[task], process=Process.sequential, verbose=False)
    raw_result = str(crew.kickoff())

    try:
        parsed = json.loads(_strip_code_fences(raw_result))
        flag_by_name = {f["name"]: f["message"] for f in parsed["flags"] if f["name"] in unsupported_names}
    except (json.JSONDecodeError, KeyError, TypeError):
        return base_output  # keep deterministic flags on parse failure

    updated_skills = [
        s.model_copy(update={"flag": flag_by_name.get(s.name, s.flag)}) for s in base_output.skills
    ]
    return base_output.model_copy(update={
        "skills": updated_skills,
        "unsupported_claims": [flag_by_name.get(n, n) for n in unsupported_names],
        "source": "llm_refined_flags",
    })


def _strip_code_fences(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    return text.strip()

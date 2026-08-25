# AI Agents (CrewAI)

> Status: **implemented (Phase 4)**. Code lives in `app/agents/`. No
> LangChain / LangGraph is used anywhere in this project — CrewAI only.
> Every agent falls back to a deterministic result if `GEMINI_API_KEY` is
> not configured — see `app/agents/llm_config.py`.

## Agent Roster

### 1. Industry Skill Analyst (`agents/industry_agent.py`)
- **Input**: target job role + a set of job descriptions
- **Output**: normalized industry skill profile with importance weights
- **Must**: normalize duplicate skill names (e.g. "Postgres" → "PostgreSQL")
- **Must not**: invent skills not present in source job descriptions

### 2. Student Skill-Gap Analyzer (`agents/skill_gap_agent.py`)
- **Input**: verified student skills + industry skill profile
- **Output**: matched / partial / missing / weak skills, gap score, priority
- **Must not**: perform business-critical score math itself — calls
  `services/scoring_service.py` for the deterministic gap formula
- **Implementation note**: this agent is kept 100% deterministic (no LLM
  call at all) since gap scoring is explicitly business-critical math.
  Until Phase 5 wires in real resume-based skill evidence, it uses
  curriculum coverage as a labeled proxy signal.

### 3. Curriculum Alignment Analyzer (`agents/curriculum_agent.py`)
- **Input**: extracted curriculum skills + industry skill profile
- **Output**: covered / partially covered / missing skills, alignment %

### 4. Curriculum / Learning Planner (`agents/roadmap_agent.py`)
- **Input**: skill gaps, curriculum gaps, target role, remaining academic
  years, current year
- **Output**: multi-year roadmap + 30-day actionable plan
- **Must**: preserve already-completed tasks when regenerating

### 5. Resume & Skill Evidence Analyzer (`agents/resume_agent.py`)
- **Input**: parsed resume (skills, projects, certifications, experience)
- **Output**: evidence-backed proficiency assessment per skill
- **Must**: flag claimed-but-unsupported skills (e.g. "Python listed as
  Advanced but only one basic project as evidence")
- **Implementation note (Phase 5)**: evidence counting and proficiency
  derivation (`services/skill_evidence_service.py`) are fully
  deterministic — a skill only in the flat skills list counts as zero
  evidence regardless of what the LLM might infer. The LLM layer only
  writes the specific wording of the "weak evidence" flag message; it
  never changes which skills get flagged or their derived proficiency
  level. Output feeds `student_skills`, which the Skill-Gap Agent (#2)
  now prefers over the Phase 4 curriculum-coverage proxy.

## Cross-Cutting Rules

- Each agent has exactly one responsibility — no agent may combine
  resume + jobs + curriculum + roadmap logic.
- All agent outputs are validated against a Pydantic schema in
  `schemas/` before being persisted or returned to the API layer.
- LLM used only for interpretation/generation; deterministic scoring,
  normalization rules, and validation live in `services/`.
- Course/resource URLs are never invented — if unverifiable, omit the URL
  rather than fabricate it.
- Role-level industry analysis is cached (`industry_skills` table) and
  reused across students targeting the same role, rather than recomputed.

## Model Configuration

Configured via `.env`: `LLM_PROVIDER=gemini`, `GEMINI_API_KEY=...`
(swap-able per environment). Never hardcode API keys in agent files.

# Security Review

Status snapshot as of Phase 7. This is a living document — re-review before
any production deployment.

## Implemented

| Control | Where | Notes |
|---|---|---|
| Authentication | Supabase Auth, JWT verified via `utils/auth_dependency.py` | Every non-public endpoint requires a valid bearer token |
| Row Level Security | All migrations (`0001`–`0004`) | Students can only read/write their own rows; verified per-table in each migration |
| Service-role key isolation | `db/supabase_client.py` | `get_service_client()` used only for backend-generated data (industry cache, curriculum/roadmap structure); never returned directly to the client |
| Secrets management | `.env` / `.env.example` | Real secrets never committed; `.gitignore` excludes `.env` in both backend and frontend |
| No secrets in frontend | `frontend/.env.example` | Only `VITE_SUPABASE_ANON_KEY` (public-by-design) and API base URL are exposed to the client — service role key and Gemini key never leave the backend |
| File type validation | `api/curriculum.py`, `api/resumes.py` | Content-type allowlist (PDF for syllabi; PDF/DOCX for resumes) |
| File size limits | Same as above | 10MB cap on both curriculum and resume uploads |
| Private file storage | Migrations `0002`/`0004` | `syllabi` and `resumes` buckets are private; storage policies restrict access to `{student_id}/...` paths matching `auth.uid()` |
| No raw stack traces to client | `utils/error_handlers.py` | Generic 500 message returned; real exception logged server-side only |
| Input validation | Pydantic schemas throughout | Every request body validated before use |
| LLM output validation | All `agents/*.py` | Every LLM response is JSON-parsed and validated against a Pydantic schema; malformed/hallucinated output falls back to deterministic result rather than being trusted |
| CORS | `main.py` | Restricted to `BACKEND_CORS_ORIGINS` from `.env`, not wildcard |
| No invented URLs | `services/course_service.py`, `services/job_source_adapter.py` | Course links limited to a small curated list of stable, real homepages; job scraping adapter checks `robots.txt` and fails closed |

## Known gaps / recommended before production

1. **Rate limiting**: no rate limiting is implemented on any endpoint (especially `/auth/*`, `/roadmap/generate`, `/gap-analysis/run-crew` — the latter can trigger LLM calls). Add a rate limiter (e.g. `slowapi` or an API gateway) before production, particularly to control LLM API cost exposure.
2. **File content scanning**: uploads are validated by declared content-type only, not by actually sniffing file magic bytes or scanning for malware. Consider adding magic-byte verification and a virus scan step (e.g. ClamAV) for production.
3. **Signed URL expiry for storage**: current storage policies grant direct read access to the owning student indefinitely; consider short-lived signed URLs for any client-side file preview feature to reduce exposure if a JWT is compromised.
4. **Audit logging**: there's no persistent audit log of who accessed/modified what. Consider adding one if compliance requirements apply.
5. **Dependency scanning**: `pip check`/`npm audit` were run manually during this build (both clean at time of writing). Add these as CI steps (see `.github/workflows/ci.yml`) so drift is caught automatically.
6. **Secrets rotation**: no rotation policy is defined for the Supabase service role key or Gemini API key. Follow your organization's standard rotation cadence.
7. **CrewAI/LLM prompt injection**: agent prompts include user-influenced data (skill names, resume text). Inputs are only ever a bounded skill/text list, not raw resume text passed wholesale to any tool with side effects — but if the LLM layer is extended to take actions (not just generate text), re-review for injection risk.

## Testing

Run `pytest` from `backend/` to execute the deterministic-logic test suite
(`backend/tests/`). These cover skill normalization, curriculum comparison,
roadmap generation/prioritization, resume evidence scoring, the skill-gap
agent, job readiness scoring, and the nudge system — all without requiring
a live Supabase connection or LLM key (fully offline, fast, deterministic).

LLM-dependent code paths (the `llm_refined`/`llm_enriched` branches in each
agent) are not covered by this suite since they require a real
`GEMINI_API_KEY` and network access; if you add one, consider adding
integration tests gated behind an environment check.

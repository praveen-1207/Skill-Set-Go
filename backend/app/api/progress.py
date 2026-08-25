"""
Stub router for 'progress'. Basic progress/completion stats are served by
`GET /roadmap/{roadmap_id}/progress` (Phase 3). This router is reserved for
richer cross-roadmap analytics and the nudge system (Phase 6).
"""
from fastapi import APIRouter

router = APIRouter(prefix="/progress", tags=["progress"])

from typing import Optional
from pydantic import BaseModel


class RoadmapGenerateRequest(BaseModel):
    curriculum_id: Optional[str] = None  # if omitted, roadmap uses pure industry priority (no curriculum-aware gap)


class RoadmapTask(BaseModel):
    id: str
    day_number: int
    week_number: int
    skill_name: str
    topic: str
    description: Optional[str] = None
    duration_minutes: int
    difficulty: str
    priority: str
    project_task: Optional[str] = None
    status: str
    completed_at: Optional[str] = None


class RoadmapGenerateResponse(BaseModel):
    roadmap_id: str
    target_role: str
    horizon_years: int
    total_tasks: int
    first_30_days: list[RoadmapTask]


class RoadmapProgressResponse(BaseModel):
    roadmap_id: str
    total_tasks: int
    completed_tasks: int
    skipped_tasks: int
    completion_percent: float
    days_behind: int
    nudge_message: Optional[str] = None


class RoadmapUpdateResponse(BaseModel):
    roadmap_id: str
    skipped_task_count: int
    affected_skills: list[str]


class TaskStatusUpdateRequest(BaseModel):
    status: str  # pending | in_progress | completed | skipped

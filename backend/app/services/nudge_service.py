"""
Nudge System (Phase 6, Rule 17).

Reuses the exact `days_behind` figure from `roadmap_persistence.compute_progress`
(same deterministic source of truth, no new drift-detection logic) and
turns it into a short, helpful (not annoying) message with a concrete
suggested next action.
"""


def build_nudge(days_behind: int, next_pending_task_topic: str | None) -> str | None:
    if days_behind <= 0:
        return None  # on track — no nudge needed, avoid pestering the student

    base = f"You are {days_behind} day{'s' if days_behind != 1 else ''} behind your roadmap."
    if next_pending_task_topic:
        return f"{base} Complete '{next_pending_task_topic}' to catch up."
    return f"{base} Check your roadmap to pick up where you left off."

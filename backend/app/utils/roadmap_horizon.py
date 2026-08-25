"""
Deterministic mapping: current academic year -> roadmap horizon (years).

Kept as plain backend logic (not LLM-derived) per the hallucination-control
principle: business-critical calculations belong in code, not the model.
"""

_HORIZON_BY_YEAR = {
    "1st": 3,
    "2nd": 2,
    "3rd": 1,
    "4th": 1,  # placement/job-readiness focused, still a 1-year horizon
}

VALID_YEARS = tuple(_HORIZON_BY_YEAR.keys())


def compute_roadmap_horizon_years(current_year: str) -> int:
    if current_year not in _HORIZON_BY_YEAR:
        raise ValueError(f"current_year must be one of {VALID_YEARS}")
    return _HORIZON_BY_YEAR[current_year]


def is_placement_focused(current_year: str) -> bool:
    return current_year == "4th"

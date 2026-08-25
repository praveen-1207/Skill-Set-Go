"""
Course/resource recommendations for missing skills (Rule 9).

CRITICAL constraint from the spec: "Never invent course URLs. If a URL
cannot be verified, do not show it as a verified resource." This module
only links to stable, well-known top-level homepages/documentation
entry-points that are extremely unlikely to be wrong or to 404 — it does
NOT attempt to link to specific individual course pages (e.g. a particular
NPTEL course ID), since those change often and can't be verified here.

If you want deep-linked, specific course recommendations, wire this up to
a real catalog API (Coursera/NPTEL/SWAYAM's own APIs) rather than
hardcoding guessed URLs — that's a Phase 7+ infrastructure decision for
the team to make with real API access.
"""

_RESOURCE_CATALOG: dict[str, list[dict]] = {
    "Python": [
        {"title": "Official Python Documentation", "provider": "python.org", "url": "https://docs.python.org/3/", "free": True},
        {"title": "freeCodeCamp — Scientific Computing with Python", "provider": "freeCodeCamp", "url": "https://www.freecodecamp.org/learn/scientific-computing-with-python/", "free": True},
    ],
    "JavaScript": [
        {"title": "MDN JavaScript Guide", "provider": "MDN Web Docs", "url": "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide", "free": True},
    ],
    "React": [
        {"title": "React Official Docs", "provider": "react.dev", "url": "https://react.dev/learn", "free": True},
    ],
    "SQL": [
        {"title": "PostgreSQL Tutorial", "provider": "postgresql.org", "url": "https://www.postgresql.org/docs/current/tutorial.html", "free": True},
    ],
    "PostgreSQL": [
        {"title": "PostgreSQL Documentation", "provider": "postgresql.org", "url": "https://www.postgresql.org/docs/", "free": True},
    ],
    "Docker": [
        {"title": "Docker Get Started Guide", "provider": "Docker", "url": "https://docs.docker.com/get-started/", "free": True},
    ],
    "Kubernetes": [
        {"title": "Kubernetes Documentation", "provider": "kubernetes.io", "url": "https://kubernetes.io/docs/home/", "free": True},
    ],
    "AWS": [
        {"title": "AWS Getting Started Resource Center", "provider": "Amazon Web Services", "url": "https://aws.amazon.com/getting-started/", "free": True},
    ],
    "Machine Learning": [
        {"title": "NPTEL — Free courses from IITs", "provider": "NPTEL", "url": "https://nptel.ac.in/", "free": True},
        {"title": "SWAYAM — Government of India free courses", "provider": "SWAYAM", "url": "https://swayam.gov.in/", "free": True},
    ],
    "Git": [
        {"title": "Git Official Documentation", "provider": "git-scm.com", "url": "https://git-scm.com/doc", "free": True},
    ],
    "REST APIs": [
        {"title": "MDN — HTTP overview", "provider": "MDN Web Docs", "url": "https://developer.mozilla.org/en-US/docs/Web/HTTP/Overview", "free": True},
    ],
    "FastAPI": [
        {"title": "FastAPI Official Documentation", "provider": "fastapi.tiangolo.com", "url": "https://fastapi.tiangolo.com/", "free": True},
    ],
}

_GENERIC_FALLBACK = [
    {"title": "NPTEL — Free courses from IITs", "provider": "NPTEL", "url": "https://nptel.ac.in/", "free": True},
    {"title": "SWAYAM — Government of India free courses", "provider": "SWAYAM", "url": "https://swayam.gov.in/", "free": True},
]


def get_course_recommendations(skill_names: list[str]) -> dict[str, list[dict]]:
    """
    Returns { skill_name: [ {title, provider, url, free}, ... ] }.
    Skills without a specific catalog entry get the generic free-platform
    fallback rather than an invented/guessed specific course link.
    """
    return {name: _RESOURCE_CATALOG.get(name, _GENERIC_FALLBACK) for name in skill_names}

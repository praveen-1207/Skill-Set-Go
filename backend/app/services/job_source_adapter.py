"""
Job description source adapters.

IMPORTANT (legal/ToS): most major job boards (LinkedIn, Indeed, Naukri,
Glassdoor) explicitly prohibit automated scraping in their Terms of
Service. Scraping them can also get the server's IP blocked. This module
uses an **adapter pattern** so the scraping target is swappable:

- `ManualSeedAdapter`  — curated skill profiles you maintain yourself
  (zero legal risk, works offline). Used as the default/fallback.
- `GenericHTMLAdapter`  — fetches and parses a given URL's visible text.
  Only use this against sources you have the right to scrape (a company's
  own careers page, a public API's HTML export, or a source you've
  licensed). Respects `robots.txt` disallow rules before fetching.

Swap in a real, licensed job-data API by adding a new adapter class that
implements `fetch_postings(role_name) -> list[JobPosting]` — nothing else
in the pipeline needs to change.
"""

from dataclasses import dataclass
from urllib.parse import urlparse
from urllib import robotparser

import httpx


@dataclass
class JobPosting:
    source: str
    source_url: str | None
    raw_text: str


class JobSourceAdapter:
    def fetch_postings(self, role_name: str) -> list[JobPosting]:
        raise NotImplementedError


class ManualSeedAdapter(JobSourceAdapter):
    """Curated fallback skill text per role — no network calls, no ToS risk."""

    _SEED_TEXT = {
        "backend developer": (
            "We are looking for a Backend Developer skilled in Python, REST APIs, "
            "FastAPI, PostgreSQL, Docker, Git, and basic AWS. Experience with CI/CD "
            "and SQL is a plus."
        ),
        "ai / machine learning": (
            "Seeking an AI/ML engineer proficient in Python, Machine Learning, "
            "Deep Learning, NumPy, Pandas, Scikit-learn, and basic MLOps including "
            "Docker and Git."
        ),
        "full stack development": (
            "Full Stack Developer needed: JavaScript, TypeScript, React, Node.js, "
            "REST APIs, SQL, Git, and Docker."
        ),
    }

    def fetch_postings(self, role_name: str) -> list[JobPosting]:
        text = self._SEED_TEXT.get(role_name.strip().lower())
        if not text:
            return []
        return [JobPosting(source="manual_seed", source_url=None, raw_text=text)]


class GenericHTMLAdapter(JobSourceAdapter):
    """
    Fetches a single URL and extracts visible text. Caller is responsible
    for only pointing this at sources they're permitted to scrape.
    """

    def __init__(self, url: str, timeout: float = 10.0):
        self.url = url
        self.timeout = timeout

    def _allowed_by_robots(self) -> bool:
        parsed = urlparse(self.url)
        robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
        rp = robotparser.RobotFileParser()
        try:
            rp.set_url(robots_url)
            rp.read()
        except Exception:
            # If robots.txt is unreachable, fail closed (do not scrape).
            return False
        return rp.can_fetch("*", self.url)

    def fetch_postings(self, role_name: str) -> list[JobPosting]:
        if not self._allowed_by_robots():
            return []
        try:
            resp = httpx.get(self.url, timeout=self.timeout, headers={"User-Agent": "SkillGapEngine/0.1"})
            resp.raise_for_status()
        except httpx.HTTPError:
            return []

        # Minimal, dependency-light text extraction (strip tags crudely).
        import re
        text = re.sub(r"<script[^>]*>.*?</script>", " ", resp.text, flags=re.S)
        text = re.sub(r"<style[^>]*>.*?</style>", " ", text, flags=re.S)
        text = re.sub(r"<[^>]+>", " ", text)
        text = re.sub(r"\s+", " ", text).strip()

        return [JobPosting(source="generic_html", source_url=self.url, raw_text=text)]


def get_default_adapter() -> JobSourceAdapter:
    return ManualSeedAdapter()

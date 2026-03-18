"""Greenhouse ATS API scraper.

Greenhouse provides a free public job board API:
https://developers.greenhouse.io/job-board.html

Many startups on Jake's target list use Greenhouse (Helion, Zap, CFS, TAE, etc.).
"""

from datetime import datetime
from typing import Any

import httpx
import structlog

from src.scrapers.base_scraper import BaseScraper, JobPosting, is_relevant_title

log = structlog.get_logger()

# Greenhouse public API base URL pattern
GREENHOUSE_API_BASE = "https://boards-api.greenhouse.io/v1/boards/{board}/jobs"


class GreenhouseScraper(BaseScraper):
    """Scraper for companies using Greenhouse ATS."""

    async def scrape(self) -> list[JobPosting]:
        """Fetch all jobs from the Greenhouse public API and filter to relevant titles."""
        api_url = self.api_endpoint or self._infer_api_url()
        if not api_url:
            log.warning("greenhouse.no_endpoint", company=self.company_name)
            return []

        async with httpx.AsyncClient(timeout=30.0) as client:
            # Fetch job listing
            response = await client.get(api_url, params={"content": "true"})
            response.raise_for_status()
            data = response.json()

        jobs: list[dict[str, Any]] = data.get("jobs", [])
        postings: list[JobPosting] = []

        for job in jobs:
            title = job.get("title", "")
            if not is_relevant_title(title):
                continue

            # Extract location
            location = job.get("location", {}).get("name", "")

            # Extract description (HTML content)
            description = job.get("content", "")

            # Parse date
            date_posted = None
            if updated_at := job.get("updated_at"):
                try:
                    date_posted = datetime.fromisoformat(updated_at.replace("Z", "+00:00"))
                except ValueError:
                    pass

            posting = self._to_posting(
                external_id=str(job.get("id", "")),
                title=title,
                description=description,
                url=job.get("absolute_url", ""),
                location=location,
                date_posted=date_posted,
                raw_data=job,
            )
            postings.append(posting)

        log.info(
            "greenhouse.scraped",
            company=self.company_name,
            total_jobs=len(jobs),
            relevant_jobs=len(postings),
        )
        return postings

    def _infer_api_url(self) -> str:
        """Infer the Greenhouse API URL from the company ID."""
        # Common pattern: board token is the company name lowercased, no spaces
        board_token = self.company_id.replace("-", "")
        return GREENHOUSE_API_BASE.format(board=board_token)

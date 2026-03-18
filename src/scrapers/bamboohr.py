"""BambooHR ATS scraper.

BambooHR provides a public job board embed API.
Used by Group14 Technologies and others.
"""

from typing import Any

import httpx
import structlog

from src.scrapers.base_scraper import BaseScraper, JobPosting, is_relevant_title

log = structlog.get_logger()

BAMBOOHR_API_BASE = "https://{company}.bamboohr.com/careers/list"


class BambooHRScraper(BaseScraper):
    """Scraper for companies using BambooHR ATS."""

    async def scrape(self) -> list[JobPosting]:
        """Fetch jobs from BambooHR job board API."""
        api_url = self.api_endpoint or self._infer_api_url()

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(api_url, headers={"Accept": "application/json"})
            response.raise_for_status()
            data = response.json()

        postings: list[JobPosting] = []

        for job in data.get("result", []):
            title = job.get("jobOpeningName", "")
            if not is_relevant_title(title):
                continue

            location_parts = []
            if city := job.get("location", {}).get("city"):
                location_parts.append(city)
            if state := job.get("location", {}).get("state"):
                location_parts.append(state)
            location = ", ".join(location_parts)

            job_id = str(job.get("id", ""))
            posting = self._to_posting(
                external_id=job_id,
                title=title,
                description=job.get("description", ""),
                url=f"https://{self.company_id}.bamboohr.com/careers/{job_id}",
                location=location,
                raw_data=job,
            )
            postings.append(posting)

        log.info("bamboohr.scraped", company=self.company_name, relevant_jobs=len(postings))
        return postings

    def _infer_api_url(self) -> str:
        """Infer the BambooHR API URL."""
        slug = self.company_id.replace("-", "")
        return BAMBOOHR_API_BASE.format(company=slug)

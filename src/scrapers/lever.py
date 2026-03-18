"""Lever ATS API scraper.

Lever provides a public postings API:
https://github.com/lever/postings-api

Used by Pacific Fusion, Realta Fusion, Thea Energy, EnerVenue, Factorial, etc.
"""

from datetime import datetime
from typing import Any

import httpx
import structlog

from src.scrapers.base_scraper import BaseScraper, JobPosting, is_relevant_title

log = structlog.get_logger()

LEVER_API_BASE = "https://api.lever.co/v0/postings/{company}"


class LeverScraper(BaseScraper):
    """Scraper for companies using Lever ATS."""

    async def scrape(self) -> list[JobPosting]:
        """Fetch all jobs from the Lever public postings API."""
        api_url = self.api_endpoint or self._infer_api_url()
        if not api_url:
            log.warning("lever.no_endpoint", company=self.company_name)
            return []

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(api_url)
            response.raise_for_status()
            jobs: list[dict[str, Any]] = response.json()

        postings: list[JobPosting] = []

        for job in jobs:
            title = job.get("text", "")
            if not is_relevant_title(title):
                continue

            # Extract location from categories
            categories = job.get("categories", {})
            location = categories.get("location", "")

            # Description from descriptionPlain or description (HTML)
            description = job.get("descriptionPlain", "") or job.get("description", "")

            # Lists (additional content sections)
            for lst in job.get("lists", []):
                description += f"\n\n{lst.get('text', '')}:\n"
                description += "\n".join(
                    f"- {item.get('text', '')}" for item in lst.get("content", [])
                )

            # Parse timestamp (Lever uses milliseconds since epoch)
            date_posted = None
            if created_at := job.get("createdAt"):
                try:
                    date_posted = datetime.fromtimestamp(created_at / 1000)
                except (ValueError, OSError):
                    pass

            posting = self._to_posting(
                external_id=job.get("id", ""),
                title=title,
                description=description,
                url=job.get("hostedUrl", ""),
                location=location,
                date_posted=date_posted,
                raw_data=job,
            )
            postings.append(posting)

        log.info(
            "lever.scraped",
            company=self.company_name,
            total_jobs=len(jobs),
            relevant_jobs=len(postings),
        )
        return postings

    def _infer_api_url(self) -> str:
        """Infer the Lever API URL from the company ID."""
        company_slug = self.company_id.replace("-", "")
        return LEVER_API_BASE.format(company=company_slug)

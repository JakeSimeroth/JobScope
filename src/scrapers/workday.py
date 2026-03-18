"""Workday ATS scraper.

Workday does not have a simple public API like Greenhouse/Lever.
This scraper uses the Workday search API endpoint that powers their job pages.

Used by Intel, Applied Materials, Lam Research, KLA, ASML, Quantinuum.
"""

from datetime import datetime
from typing import Any

import httpx
import structlog

from src.scrapers.base_scraper import BaseScraper, JobPosting, is_relevant_title

log = structlog.get_logger()


class WorkdayScraper(BaseScraper):
    """Scraper for companies using Workday ATS.

    Workday career pages use a JSON API internally. The endpoint pattern is:
    https://{company}.wd5.myworkdayjobs.com/wday/cxs/{company}/{site}/jobs
    The exact subdomain and site vary per company.
    """

    async def scrape(self) -> list[JobPosting]:
        """Fetch jobs from Workday search API."""
        api_url = self.api_endpoint
        if not api_url:
            log.warning(
                "workday.no_endpoint",
                company=self.company_name,
                hint="Workday URLs must be configured manually per company",
            )
            return []

        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

        # Workday search payload
        payload = {
            "appliedFacets": {},
            "limit": 20,
            "offset": 0,
            "searchText": "engineer",
        }

        postings: list[JobPosting] = []

        async with httpx.AsyncClient(timeout=30.0) as client:
            while True:
                response = await client.post(api_url, json=payload, headers=headers)
                response.raise_for_status()
                data = response.json()

                job_postings = data.get("jobPostings", [])
                if not job_postings:
                    break

                for job in job_postings:
                    title = job.get("title", "")
                    if not is_relevant_title(title):
                        continue

                    # Build full URL from external path
                    external_path = job.get("externalPath", "")
                    url = f"{self.careers_url}{external_path}" if external_path else ""

                    date_posted = None
                    if posted_on := job.get("postedOn"):
                        try:
                            date_posted = datetime.fromisoformat(posted_on)
                        except ValueError:
                            pass

                    posting = self._to_posting(
                        external_id=job.get("bulletFields", [""])[0] if job.get("bulletFields") else title,
                        title=title,
                        description=job.get("descriptionPlainText", ""),
                        url=url,
                        location=job.get("locationsText", ""),
                        date_posted=date_posted,
                        raw_data=job,
                    )
                    postings.append(posting)

                # Paginate
                total = data.get("total", 0)
                payload["offset"] += payload["limit"]
                if payload["offset"] >= total:
                    break

        log.info("workday.scraped", company=self.company_name, relevant_jobs=len(postings))
        return postings

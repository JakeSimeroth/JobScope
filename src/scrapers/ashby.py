"""Ashby ATS scraper.

Ashby provides a job board API used by some startups.
"""

from datetime import datetime
from typing import Any

import httpx
import structlog

from src.scrapers.base_scraper import BaseScraper, JobPosting, is_relevant_title

log = structlog.get_logger()


class AshbyScraper(BaseScraper):
    """Scraper for companies using Ashby ATS."""

    async def scrape(self) -> list[JobPosting]:
        """Fetch jobs from Ashby job board API."""
        api_url = self.api_endpoint
        if not api_url:
            log.warning("ashby.no_endpoint", company=self.company_name)
            return []

        payload = {"apiKey": self.company_id}

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                "https://jobs.ashbyhq.com/api/non-user-graphql",
                json={
                    "operationName": "ApiJobBoardWithTeams",
                    "variables": {"organizationHostedJobsPageName": self.company_id},
                    "query": """
                        query ApiJobBoardWithTeams($organizationHostedJobsPageName: String!) {
                            jobBoard: jobBoardWithTeams(
                                organizationHostedJobsPageName: $organizationHostedJobsPageName
                            ) {
                                teams {
                                    jobs {
                                        id
                                        title
                                        locationName
                                        employmentType
                                        publishedDate
                                    }
                                }
                            }
                        }
                    """,
                },
            )
            response.raise_for_status()
            data = response.json()

        postings: list[JobPosting] = []
        board = data.get("data", {}).get("jobBoard", {})

        for team in board.get("teams", []):
            for job in team.get("jobs", []):
                title = job.get("title", "")
                if not is_relevant_title(title):
                    continue

                date_posted = None
                if pub_date := job.get("publishedDate"):
                    try:
                        date_posted = datetime.fromisoformat(pub_date)
                    except ValueError:
                        pass

                job_id = job.get("id", "")
                posting = self._to_posting(
                    external_id=job_id,
                    title=title,
                    url=f"https://jobs.ashbyhq.com/{self.company_id}/{job_id}",
                    location=job.get("locationName", ""),
                    date_posted=date_posted,
                    raw_data=job,
                )
                postings.append(posting)

        log.info("ashby.scraped", company=self.company_name, relevant_jobs=len(postings))
        return postings

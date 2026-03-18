"""LinkedIn job scraper (fallback).

LinkedIn does not provide a public job search API. This scraper uses
the public job search page with query parameters as a best-effort fallback.

Note: LinkedIn actively blocks scraping. This should only be used when
no other ATS scraper is available for a company.
"""

from typing import Any
from urllib.parse import quote_plus

import httpx
import structlog
from bs4 import BeautifulSoup

from src.scrapers.base_scraper import BaseScraper, JobPosting, is_relevant_title

log = structlog.get_logger()


class LinkedInScraper(BaseScraper):
    """Fallback scraper using LinkedIn public job search."""

    async def scrape(self) -> list[JobPosting]:
        """Search LinkedIn for jobs at this company.

        Uses the public job search URL which returns limited results
        but does not require authentication.
        """
        query = f"{self.company_name} engineer"
        search_url = (
            f"https://www.linkedin.com/jobs/search/"
            f"?keywords={quote_plus(query)}&location=United+States"
        )

        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
        }

        async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
            try:
                response = await client.get(search_url, headers=headers)
                response.raise_for_status()
            except httpx.HTTPError:
                log.warning("linkedin.blocked", company=self.company_name)
                return []

        soup = BeautifulSoup(response.text, "lxml")
        postings: list[JobPosting] = []

        # LinkedIn public search results are in specific card elements
        job_cards = soup.select("div.base-card")

        for card in job_cards:
            title_el = card.select_one("h3.base-search-card__title")
            company_el = card.select_one("h4.base-search-card__subtitle")
            location_el = card.select_one("span.job-search-card__location")
            link_el = card.select_one("a.base-card__full-link")

            if not title_el:
                continue

            title = title_el.get_text(strip=True)
            company = company_el.get_text(strip=True) if company_el else ""

            # Verify this is actually for our target company
            if self.company_name.lower() not in company.lower():
                continue

            if not is_relevant_title(title):
                continue

            posting = self._to_posting(
                external_id=f"li-{hash(title + company)}",
                title=title,
                url=link_el.get("href", "") if link_el else "",
                location=location_el.get_text(strip=True) if location_el else "",
            )
            postings.append(posting)

        log.info("linkedin.scraped", company=self.company_name, relevant_jobs=len(postings))
        return postings

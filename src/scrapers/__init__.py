"""Job board scrapers."""

from src.scrapers.base_scraper import BaseScraper, JobPosting
from src.scrapers.greenhouse import GreenhouseScraper
from src.scrapers.lever import LeverScraper
from src.scrapers.workday import WorkdayScraper
from src.scrapers.bamboohr import BambooHRScraper
from src.scrapers.ashby import AshbyScraper
from src.scrapers.linkedin import LinkedInScraper
from src.config import settings

import json
from typing import Any

import structlog

log = structlog.get_logger()

SCRAPER_MAP: dict[str, type[BaseScraper]] = {
    "greenhouse": GreenhouseScraper,
    "lever": LeverScraper,
    "workday": WorkdayScraper,
    "bamboohr": BambooHRScraper,
    "ashby": AshbyScraper,
    "linkedin": LinkedInScraper,
}


async def run_all_scrapers() -> list[JobPosting]:
    """Run scrapers for all target companies and collect postings."""
    companies_path = settings.data_dir / "companies.json"
    with open(companies_path) as f:
        raw = json.load(f)
    # Support both flat list and nested {"companies": [...]} format
    companies: list[dict[str, Any]] = raw if isinstance(raw, list) else raw.get("companies", [])

    all_postings: list[JobPosting] = []

    for company in companies:
        ats_type = company.get("ats_type", "custom")
        scraper_cls = SCRAPER_MAP.get(ats_type)
        if scraper_cls is None:
            log.warning("scraper.unsupported", company=company["name"], ats_type=ats_type)
            continue

        scraper = scraper_cls(company)
        try:
            postings = await scraper.scrape()
            all_postings.extend(postings)
            log.info("scraper.done", company=company["name"], count=len(postings))
        except Exception:
            log.exception("scraper.error", company=company["name"])

    return all_postings

"""Abstract base class for job board scrapers."""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class JobPosting(BaseModel):
    """Represents a single job posting scraped from a job board."""

    id: str = ""
    company: str
    company_id: str = ""
    sector: str = ""
    title: str
    description: str = ""
    url: str = ""
    location: str = ""
    date_posted: datetime | None = None
    date_found: datetime = Field(default_factory=datetime.now)
    ats_type: str = ""
    raw_data: dict[str, Any] = Field(default_factory=dict)


# Relevant job title keywords for filtering
RELEVANT_TITLES: list[str] = [
    "mechanical engineer",
    "hardware engineer",
    "design engineer",
    "systems engineer",
    "test engineer",
    "manufacturing engineer",
    "r&d engineer",
    "thermal engineer",
    "structural engineer",
    "commissioning engineer",
    "integration engineer",
    "prototype engineer",
    "research engineer",
    "principal engineer",
    "senior engineer",
    "staff engineer",
]


def is_relevant_title(title: str) -> bool:
    """Check if a job title is relevant to Jake's target roles."""
    title_lower = title.lower()
    return any(keyword in title_lower for keyword in RELEVANT_TITLES)


class BaseScraper(ABC):
    """Abstract base class for all job board scrapers."""

    def __init__(self, company: dict[str, Any]) -> None:
        self.company = company
        self.company_name: str = company["name"]
        self.company_id: str = company["id"]
        self.sector: str = company.get("sector", "")
        self.careers_url: str = company.get("careers_url", "")
        self.api_endpoint: str = company.get("api_endpoint", "")

    @abstractmethod
    async def scrape(self) -> list[JobPosting]:
        """Scrape job postings from this company's career page."""
        ...

    def _to_posting(
        self,
        *,
        external_id: str,
        title: str,
        description: str = "",
        url: str = "",
        location: str = "",
        date_posted: datetime | None = None,
        raw_data: dict[str, Any] | None = None,
    ) -> JobPosting:
        """Create a JobPosting from scraped data."""
        return JobPosting(
            id=f"{self.company_id}:{external_id}",
            company=self.company_name,
            company_id=self.company_id,
            sector=self.sector,
            title=title,
            description=description,
            url=url,
            location=location,
            date_posted=date_posted,
            ats_type=self.__class__.__name__.replace("Scraper", "").lower(),
            raw_data=raw_data or {},
        )

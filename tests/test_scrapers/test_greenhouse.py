"""Tests for the Greenhouse ATS scraper."""

import pytest
import respx
from httpx import Response

from src.scrapers.base_scraper import is_relevant_title
from src.scrapers.greenhouse import GreenhouseScraper


def _make_company(
    name: str = "Helion Energy",
    company_id: str = "helion",
    sector: str = "fusion",
    api_endpoint: str = "",
) -> dict:
    return {
        "name": name,
        "id": company_id,
        "sector": sector,
        "careers_url": "",
        "api_endpoint": api_endpoint,
    }


MOCK_GREENHOUSE_RESPONSE = {
    "jobs": [
        {
            "id": 101,
            "title": "Mechanical Engineer - Fusion Hardware",
            "location": {"name": "Everett, WA"},
            "content": "<p>Design plasma-facing components. Requirements: SolidWorks, FEA, GD&T.</p>",
            "updated_at": "2026-03-10T18:00:00Z",
            "absolute_url": "https://boards.greenhouse.io/helion/jobs/101",
        },
        {
            "id": 102,
            "title": "Software Engineer - Backend",
            "location": {"name": "Remote"},
            "content": "<p>Build internal tooling. Requirements: Python, AWS, PostgreSQL.</p>",
            "updated_at": "2026-03-09T12:00:00Z",
            "absolute_url": "https://boards.greenhouse.io/helion/jobs/102",
        },
        {
            "id": 103,
            "title": "Senior Design Engineer",
            "location": {"name": "Everett, WA"},
            "content": "<p>Lead mechanical design for next-gen reactor components.</p>",
            "updated_at": "2026-03-11T08:00:00Z",
            "absolute_url": "https://boards.greenhouse.io/helion/jobs/103",
        },
        {
            "id": 104,
            "title": "Recruiter",
            "location": {"name": "Everett, WA"},
            "content": "<p>Talent acquisition role.</p>",
            "updated_at": "2026-03-08T08:00:00Z",
            "absolute_url": "https://boards.greenhouse.io/helion/jobs/104",
        },
    ]
}


@pytest.mark.asyncio
@respx.mock
async def test_scrape_parses_greenhouse_api_response():
    """GreenhouseScraper should parse jobs from the API and filter to relevant titles."""
    api_url = "https://boards-api.greenhouse.io/v1/boards/helion/jobs"
    respx.get(api_url).mock(return_value=Response(200, json=MOCK_GREENHOUSE_RESPONSE))

    scraper = GreenhouseScraper(_make_company())
    postings = await scraper.scrape()

    # "Mechanical Engineer - Fusion Hardware" and "Senior Design Engineer" are relevant;
    # "Software Engineer - Backend" and "Recruiter" are not.
    assert len(postings) == 2

    titles = {p.title for p in postings}
    assert "Mechanical Engineer - Fusion Hardware" in titles
    assert "Senior Design Engineer" in titles

    # Verify fields are populated correctly
    hw_posting = next(p for p in postings if "Fusion Hardware" in p.title)
    assert hw_posting.location == "Everett, WA"
    assert hw_posting.url == "https://boards.greenhouse.io/helion/jobs/101"
    assert hw_posting.company == "Helion Energy"
    assert hw_posting.sector == "fusion"
    assert hw_posting.date_posted is not None
    assert "SolidWorks" in hw_posting.description


@pytest.mark.asyncio
@respx.mock
async def test_scrape_returns_empty_for_no_relevant_jobs():
    """If no jobs match relevant titles, the result list should be empty."""
    api_url = "https://boards-api.greenhouse.io/v1/boards/helion/jobs"
    irrelevant_response = {
        "jobs": [
            {
                "id": 200,
                "title": "Marketing Manager",
                "location": {"name": "Remote"},
                "content": "<p>Lead marketing campaigns.</p>",
                "updated_at": "2026-03-10T12:00:00Z",
                "absolute_url": "https://boards.greenhouse.io/helion/jobs/200",
            },
        ]
    }
    respx.get(api_url).mock(return_value=Response(200, json=irrelevant_response))

    scraper = GreenhouseScraper(_make_company())
    postings = await scraper.scrape()
    assert postings == []


@pytest.mark.asyncio
@respx.mock
async def test_scrape_uses_explicit_api_endpoint():
    """When api_endpoint is provided, it should be used instead of the inferred URL."""
    custom_url = "https://boards-api.greenhouse.io/v1/boards/custom-board/jobs"
    respx.get(custom_url).mock(return_value=Response(200, json={"jobs": []}))

    company = _make_company(api_endpoint=custom_url)
    scraper = GreenhouseScraper(company)
    postings = await scraper.scrape()
    assert postings == []
    assert respx.calls.last.request.url.host == "boards-api.greenhouse.io"


class TestIsRelevantTitle:
    """Unit tests for the title relevance filter."""

    @pytest.mark.parametrize(
        "title",
        [
            "Mechanical Engineer",
            "Senior Mechanical Engineer",
            "Mechanical Engineer - Fusion Systems",
            "Hardware Engineer II",
            "Design Engineer",
            "Test Engineer - Qualification",
            "Manufacturing Engineer",
            "R&D Engineer",
            "Thermal Engineer",
            "Structural Engineer",
            "Principal Engineer - Mechanical",
            "Staff Engineer",
        ],
    )
    def test_relevant_titles_accepted(self, title: str):
        assert is_relevant_title(title) is True

    @pytest.mark.parametrize(
        "title",
        [
            "Software Engineer",
            "Recruiter",
            "Marketing Manager",
            "Data Scientist",
            "Product Manager",
            "Accountant",
            "HR Business Partner",
        ],
    )
    def test_irrelevant_titles_rejected(self, title: str):
        assert is_relevant_title(title) is False

"""Filter job postings to only target companies."""

import json
from typing import Any

from src.config import settings
from src.scrapers.base_scraper import JobPosting


class CompanyFilter:
    """Filters postings to only include target companies from companies.json."""

    def __init__(self) -> None:
        path = settings.data_dir / "companies.json"
        with open(path) as f:
            raw = json.load(f)
        # Support both flat list and nested {"companies": [...]} format
        companies: list[dict[str, Any]] = raw if isinstance(raw, list) else raw.get("companies", [])
        self.target_ids = {c["id"] for c in companies}
        self.target_names = {c["name"].lower() for c in companies}

    def filter(self, postings: list[JobPosting]) -> list[JobPosting]:
        """Keep only postings from target companies."""
        return [
            p for p in postings
            if p.company_id in self.target_ids or p.company.lower() in self.target_names
        ]

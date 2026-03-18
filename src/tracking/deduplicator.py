"""Deduplication logic for job postings.

Prevents re-processing jobs that have already been seen, even if
the scraper encounters them again (e.g., reposted roles).
"""

import hashlib

from src.scrapers.base_scraper import JobPosting


def posting_fingerprint(posting: JobPosting) -> str:
    """Generate a unique fingerprint for a job posting.

    Uses company + title + location to detect duplicates even when
    the external ID changes (e.g., role reposted with new ID).
    """
    key = f"{posting.company.lower()}|{posting.title.lower()}|{posting.location.lower()}"
    return hashlib.sha256(key.encode()).hexdigest()[:16]


def deduplicate_postings(postings: list[JobPosting]) -> list[JobPosting]:
    """Remove duplicate postings from a batch (in-memory dedup)."""
    seen: set[str] = set()
    unique: list[JobPosting] = []

    for posting in postings:
        fp = posting_fingerprint(posting)
        if fp not in seen:
            seen.add(fp)
            unique.append(posting)

    return unique

"""Tests for the job posting deduplication logic."""

from datetime import datetime

import pytest

from src.scrapers.base_scraper import JobPosting
from src.tracking.deduplicator import deduplicate_postings, posting_fingerprint


def _make_posting(
    company: str = "Helion Energy",
    title: str = "Mechanical Engineer",
    location: str = "Everett, WA",
    external_id: str = "101",
) -> JobPosting:
    return JobPosting(
        id=f"{company.lower().replace(' ', '-')}:{external_id}",
        company=company,
        title=title,
        location=location,
        description="A job posting.",
        url=f"https://example.com/jobs/{external_id}",
    )


class TestPostingFingerprint:
    """Tests for the posting_fingerprint() function."""

    def test_fingerprint_is_deterministic(self):
        """The same posting should always produce the same fingerprint."""
        posting = _make_posting()
        fp1 = posting_fingerprint(posting)
        fp2 = posting_fingerprint(posting)
        assert fp1 == fp2

    def test_fingerprint_is_hex_string(self):
        """The fingerprint should be a 16-character hex string."""
        posting = _make_posting()
        fp = posting_fingerprint(posting)
        assert len(fp) == 16
        assert all(c in "0123456789abcdef" for c in fp)

    def test_same_content_different_objects_same_fingerprint(self):
        """Two distinct JobPosting objects with the same key fields should match."""
        p1 = _make_posting(external_id="101")
        p2 = _make_posting(external_id="202")  # Different external ID
        # Same company + title + location => same fingerprint
        assert posting_fingerprint(p1) == posting_fingerprint(p2)

    def test_different_title_different_fingerprint(self):
        """Postings with different titles should have different fingerprints."""
        p1 = _make_posting(title="Mechanical Engineer")
        p2 = _make_posting(title="Thermal Engineer")
        assert posting_fingerprint(p1) != posting_fingerprint(p2)

    def test_different_company_different_fingerprint(self):
        """Postings at different companies should have different fingerprints."""
        p1 = _make_posting(company="Helion Energy")
        p2 = _make_posting(company="Commonwealth Fusion")
        assert posting_fingerprint(p1) != posting_fingerprint(p2)

    def test_different_location_different_fingerprint(self):
        """Postings at different locations should have different fingerprints."""
        p1 = _make_posting(location="Everett, WA")
        p2 = _make_posting(location="Cambridge, MA")
        assert posting_fingerprint(p1) != posting_fingerprint(p2)

    def test_fingerprint_is_case_insensitive(self):
        """Fingerprinting should be case-insensitive (company/title/location are lowered)."""
        p1 = _make_posting(company="Helion Energy", title="Mechanical Engineer")
        p2 = _make_posting(company="helion energy", title="mechanical engineer")
        assert posting_fingerprint(p1) == posting_fingerprint(p2)


class TestDeduplicatePostings:
    """Tests for the deduplicate_postings() function."""

    def test_removes_exact_duplicates(self):
        """Identical postings should be deduplicated to one."""
        posting = _make_posting()
        result = deduplicate_postings([posting, posting, posting])
        assert len(result) == 1

    def test_removes_reposted_duplicates(self):
        """Postings with same company/title/location but different IDs should dedup."""
        p1 = _make_posting(external_id="101")
        p2 = _make_posting(external_id="202")  # Reposted with new ID
        p3 = _make_posting(external_id="303")  # Reposted again

        result = deduplicate_postings([p1, p2, p3])
        assert len(result) == 1
        # The first one encountered should be kept
        assert result[0].id == p1.id

    def test_preserves_distinct_postings(self):
        """Postings with different titles at the same company should all be kept."""
        postings = [
            _make_posting(title="Mechanical Engineer"),
            _make_posting(title="Thermal Engineer"),
            _make_posting(title="Design Engineer"),
        ]
        result = deduplicate_postings(postings)
        assert len(result) == 3

    def test_preserves_same_title_different_companies(self):
        """Same title at different companies should be kept."""
        postings = [
            _make_posting(company="Helion Energy"),
            _make_posting(company="Commonwealth Fusion"),
            _make_posting(company="TAE Technologies"),
        ]
        result = deduplicate_postings(postings)
        assert len(result) == 3

    def test_empty_list(self):
        """Deduplicating an empty list should return an empty list."""
        result = deduplicate_postings([])
        assert result == []

    def test_single_posting(self):
        """A single posting should pass through unchanged."""
        posting = _make_posting()
        result = deduplicate_postings([posting])
        assert len(result) == 1
        assert result[0] is posting

    def test_mixed_duplicates_and_unique(self):
        """A mix of duplicates and unique postings should be correctly deduped."""
        postings = [
            _make_posting(company="Helion", title="ME", location="WA", external_id="1"),
            _make_posting(company="CFS", title="ME", location="MA", external_id="2"),
            _make_posting(company="Helion", title="ME", location="WA", external_id="3"),  # dup of [0]
            _make_posting(company="TAE", title="ME", location="CA", external_id="4"),
            _make_posting(company="CFS", title="ME", location="MA", external_id="5"),  # dup of [1]
        ]
        result = deduplicate_postings(postings)
        assert len(result) == 3

    def test_preserves_order(self):
        """The first occurrence of each unique posting should be preserved in order."""
        postings = [
            _make_posting(company="Alpha", external_id="1"),
            _make_posting(company="Beta", external_id="2"),
            _make_posting(company="Alpha", external_id="3"),  # dup
            _make_posting(company="Gamma", external_id="4"),
        ]
        result = deduplicate_postings(postings)
        assert len(result) == 3
        assert result[0].company == "Alpha"
        assert result[1].company == "Beta"
        assert result[2].company == "Gamma"

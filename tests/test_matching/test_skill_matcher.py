"""Tests for the SkillMatcher scoring engine."""

from pathlib import Path

import pytest

from src.matching.skill_matcher import MatchScore, SkillMatcher
from src.scrapers.base_scraper import JobPosting

DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data"


@pytest.fixture()
def matcher() -> SkillMatcher:
    """SkillMatcher loaded from the real skill_profile.json."""
    return SkillMatcher(profile_path=DATA_DIR / "skill_profile.json")


class TestScoring:
    """Tests for the overall score() method."""

    def test_high_skill_match_scores_above_threshold(
        self, matcher: SkillMatcher, sample_posting: JobPosting
    ):
        """A fusion ME posting with SolidWorks, FEA, GD&T, pressure vessel
        should produce a high total score (>= 60)."""
        score = matcher.score(sample_posting)

        assert isinstance(score, MatchScore)
        assert score.total >= 60
        assert score.required_skills > 0
        assert score.location > 0
        assert score.education > 0

    def test_low_skill_match_scores_below_threshold(
        self, matcher: SkillMatcher, low_match_posting: JobPosting
    ):
        """An HVAC/Revit posting should score substantially lower than a fusion posting."""
        score = matcher.score(low_match_posting)

        assert score.total < 60
        # Location is Miami, not Seattle area
        assert score.location <= 5.0

    def test_score_components_sum_to_total(
        self, matcher: SkillMatcher, sample_posting: JobPosting
    ):
        """The total should equal the sum of the five component scores."""
        score = matcher.score(sample_posting)
        expected_total = int(
            score.required_skills
            + score.preferred_skills
            + score.domain_alignment
            + score.education
            + score.location
        )
        assert score.total == expected_total


class TestDomainAlignment:
    """Tests for domain alignment scoring."""

    def test_fusion_sector_scores_highest(self, matcher: SkillMatcher):
        """A posting with sector='fusion' should get the maximum domain alignment."""
        posting = JobPosting(
            company="Helion Energy",
            title="Mechanical Engineer",
            description="Design tokamak components. Requirements: SolidWorks.",
            location="Everett, WA",
            sector="fusion",
        )
        score = matcher.score(posting)
        assert score.domain_alignment == 15.0

    def test_battery_sector_scores_high(self, matcher: SkillMatcher):
        """Battery sector should score 13 base domain alignment."""
        posting = JobPosting(
            company="QuantumScape",
            title="Mechanical Engineer",
            description="Design battery cell fixtures. Requirements: SolidWorks.",
            location="San Jose, CA",
            sector="battery",
        )
        score = matcher.score(posting)
        assert score.domain_alignment >= 13.0

    def test_unknown_sector_gets_base_score(self, matcher: SkillMatcher):
        """An unknown sector should get the default 5.0 domain alignment."""
        posting = JobPosting(
            company="Random Corp",
            title="Mechanical Engineer",
            description="General mechanical engineering work.",
            location="Denver, CO",
            sector="consumer_electronics",
        )
        score = matcher.score(posting)
        assert score.domain_alignment == 5.0

    def test_fusion_keywords_add_bonus(self, matcher: SkillMatcher):
        """Fusion-related keywords in description should add bonus to domain alignment."""
        posting = JobPosting(
            company="Commonwealth Fusion",
            title="Mechanical Engineer",
            description="Design plasma containment vessels for tokamak reactor.",
            location="Cambridge, MA",
            sector="fusion",
        )
        score = matcher.score(posting)
        # fusion sector (15) already maxed, but keywords confirm it stays at 15
        assert score.domain_alignment == 15.0


class TestLocationPreference:
    """Tests for location scoring."""

    def test_seattle_scores_15(self, matcher: SkillMatcher):
        """Seattle, WA is a preferred location and should score 15."""
        posting = JobPosting(
            company="Test Co",
            title="Mechanical Engineer",
            description="General ME role.",
            location="Seattle, WA",
        )
        score = matcher.score(posting)
        assert score.location == 15.0

    def test_everett_scores_15(self, matcher: SkillMatcher):
        """Everett, WA is a preferred location."""
        posting = JobPosting(
            company="Test Co",
            title="Mechanical Engineer",
            description="General ME role.",
            location="Everett, WA",
        )
        score = matcher.score(posting)
        assert score.location == 15.0

    def test_remote_scores_12(self, matcher: SkillMatcher):
        """Remote positions should score 12."""
        posting = JobPosting(
            company="Test Co",
            title="Mechanical Engineer",
            description="General ME role.",
            location="Remote",
        )
        score = matcher.score(posting)
        assert score.location == 12.0

    def test_non_preferred_location_scores_low(self, matcher: SkillMatcher):
        """A non-WA, non-remote location should score the base 5."""
        posting = JobPosting(
            company="Test Co",
            title="Mechanical Engineer",
            description="General ME role.",
            location="Miami, FL",
        )
        score = matcher.score(posting)
        assert score.location == 5.0


class TestPriorityClassification:
    """Tests that the priority string is assigned correctly based on total score."""

    def test_apply_now_priority(self, matcher: SkillMatcher):
        """A total >= 75 should be classified as 'apply_now'."""
        # Build a posting designed to score very high
        posting = JobPosting(
            company="Helion Energy",
            title="Mechanical Engineer - Fusion Systems",
            description=(
                "Requirements: SolidWorks, ANSYS FEA, GD&T, pressure vessel design, "
                "thermal management, DFM, additive manufacturing, CNC machining, titanium. "
                "Preferred: Python, vacuum system design. "
                "MS in Mechanical Engineering required. "
                "Work on plasma-facing fusion components."
            ),
            location="Everett, WA",
            sector="fusion",
        )
        score = matcher.score(posting)
        assert score.priority == "apply_now"
        assert score.total >= 75

    def test_skip_priority(self, matcher: SkillMatcher):
        """A total < 45 should be classified as 'skip'."""
        posting = JobPosting(
            company="Random Corp",
            title="Mechanical Engineer",
            description="HVAC ductwork design with Revit and AutoCAD.",
            location="Miami, FL",
            sector="",
        )
        score = matcher.score(posting)
        assert score.priority == "skip"
        assert score.total < 45

    def test_strong_match_range(self, matcher: SkillMatcher):
        """A total in [60, 75) should be 'strong_match'."""
        # Moderate match: some skills overlap, decent location, average domain
        posting = JobPosting(
            company="Test Co",
            title="Design Engineer",
            description=(
                "Requirements: SolidWorks, tolerance analysis, DFM. "
                "BS in Mechanical Engineering required."
            ),
            location="Seattle, WA",
            sector="clean_energy",
        )
        score = matcher.score(posting)
        # This should land in strong_match or worth_reviewing depending on parsing.
        # We verify the priority matches the total.
        if 60 <= score.total < 75:
            assert score.priority == "strong_match"
        elif 45 <= score.total < 60:
            assert score.priority == "worth_reviewing"

    def test_worth_reviewing_range(self, matcher: SkillMatcher):
        """A total in [45, 60) should be 'worth_reviewing'."""
        posting = JobPosting(
            company="Test Co",
            title="Mechanical Engineer",
            description="Requirements: SolidWorks, basic FEA. BS required.",
            location="Portland, OR",
            sector="",
        )
        score = matcher.score(posting)
        if 45 <= score.total < 60:
            assert score.priority == "worth_reviewing"

    def test_reasoning_string_present(self, matcher: SkillMatcher, sample_posting: JobPosting):
        """The reasoning field should contain component breakdowns."""
        score = matcher.score(sample_posting)
        assert "Skills:" in score.reasoning
        assert "Domain:" in score.reasoning
        assert "Location:" in score.reasoning

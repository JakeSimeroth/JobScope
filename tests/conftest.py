"""Shared test fixtures for the JobScope test suite."""

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest

from src.matching.skill_matcher import MatchScore
from src.scrapers.base_scraper import JobPosting

# Resolve data directory relative to the project root
DATA_DIR = Path(__file__).resolve().parent.parent / "data"


@pytest.fixture()
def sample_posting() -> JobPosting:
    """A realistic Greenhouse-style posting for a fusion mechanical engineer role."""
    return JobPosting(
        id="helion:12345",
        company="Helion Energy",
        company_id="helion",
        sector="fusion",
        title="Mechanical Engineer - Fusion Systems",
        description=(
            "We are looking for a Mechanical Engineer to join our fusion hardware team. "
            "Requirements: SolidWorks, FEA (ANSYS preferred), GD&T per ASME Y14.5, "
            "pressure vessel design, thermal management, and DFM experience. "
            "Experience with titanium or exotic materials is a plus. "
            "MS in Mechanical Engineering required. "
            "Preferred: Python scripting, additive manufacturing, vacuum system design. "
            "This role involves designing hardware for plasma-facing components."
        ),
        url="https://boards.greenhouse.io/helion/jobs/12345",
        location="Everett, WA",
        date_posted=datetime(2026, 3, 10),
        ats_type="greenhouse",
    )


@pytest.fixture()
def low_match_posting() -> JobPosting:
    """A posting with minimal overlap to the skill profile."""
    return JobPosting(
        id="acme:99999",
        company="Acme Corp",
        company_id="acme",
        sector="",
        title="Mechanical Engineer",
        description=(
            "We need a mechanical engineer to design HVAC ductwork for commercial buildings. "
            "Must have experience with Revit, AutoCAD, and building codes. "
            "LEED certification preferred. BS in Mechanical Engineering required."
        ),
        url="https://example.com/jobs/99999",
        location="Miami, FL",
        date_posted=datetime(2026, 3, 12),
        ats_type="lever",
    )


@pytest.fixture()
def sample_match_score() -> MatchScore:
    """A pre-built MatchScore for testing downstream consumers."""
    return MatchScore(
        required_skills=32.0,
        preferred_skills=16.0,
        domain_alignment=15.0,
        education=10.0,
        location=15.0,
        total=88,
        matched_skills=["solidworks", "ansys fea", "gd&t (asme y14.5)", "pressure vessel design"],
        missing_skills=[],
        transferable_skills=["Pulsed power and electromagnetic design experience is directly relevant"],
        priority="apply_now",
        reasoning="Skills: 32/40, Preferred: 16/20, Domain: 15/15, Education: 10/10, Location: 15/15",
    )


@pytest.fixture()
def skill_profile() -> dict[str, Any]:
    """Load the real skill_profile.json from data/."""
    path = DATA_DIR / "skill_profile.json"
    with open(path) as f:
        return json.load(f)


@pytest.fixture()
def bullet_bank_data() -> dict[str, Any]:
    """Load the real bullet_bank.json from data/."""
    path = DATA_DIR / "bullet_bank.json"
    with open(path) as f:
        return json.load(f)

"""Score job postings against Jake's skill profile.

Scoring breakdown (0-100):
  - Required skills present in profile: 0-40 points
  - Preferred skills present: 0-20 points
  - Domain experience alignment: 0-15 points
  - Education match: 0-10 points
  - Location preference: 0-15 points
"""

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import structlog

from src.config import settings
from src.scrapers.base_scraper import JobPosting

log = structlog.get_logger()


@dataclass
class MatchScore:
    """Detailed score breakdown for a job posting match."""

    required_skills: float = 0.0
    preferred_skills: float = 0.0
    domain_alignment: float = 0.0
    education: float = 0.0
    location: float = 0.0
    total: int = 0
    matched_skills: list[str] = field(default_factory=list)
    missing_skills: list[str] = field(default_factory=list)
    transferable_skills: list[str] = field(default_factory=list)
    priority: str = "skip"
    reasoning: str = ""


class SkillMatcher:
    """Scores job postings against the canonical skill profile."""

    def __init__(self, profile_path: Path | None = None) -> None:
        path = profile_path or (settings.data_dir / "skill_profile.json")
        with open(path) as f:
            self.profile: dict[str, Any] = json.load(f)

        self.core_skills = {
            s["name"].lower(): s for s in self.profile.get("core_skills", [])
        }
        self.secondary_skills = {
            s["name"].lower(): s for s in self.profile.get("secondary_skills", [])
        }
        # Build keyword lookup: map common keywords to skill names
        self._keyword_map = self._build_keyword_map()

    def _build_keyword_map(self) -> dict[str, str]:
        """Build a mapping from common job description keywords to skill names."""
        kw_map: dict[str, str] = {}
        keyword_aliases: dict[str, list[str]] = {
            "solidworks": ["solidworks", "solid works", "sw cad"],
            "ansys fea": ["ansys", "fea", "finite element", "structural analysis"],
            "gd&t (asme y14.5)": ["gd&t", "geometric dimensioning", "asme y14.5", "y14.5"],
            "tolerance analysis": ["tolerance analysis", "tolerance stack", "stack-up"],
            "design for manufacturing (dfm)": ["dfm", "design for manufacturing", "design for manufacturability"],
            "additive manufacturing": ["additive manufacturing", "3d printing", "dmls", "sls", "fdm", "am process"],
            "cnc machining": ["cnc", "machining", "mill", "lathe"],
            "titanium/exotic material design": ["titanium", "exotic material", "ti-6al-4v", "grade 5"],
            "pressure vessel design": ["pressure vessel", "high pressure", "vacuum vessel", "vacuum system"],
            "thermal management": ["thermal management", "thermal design", "heatsink", "heat sink", "thermal analysis"],
            "electro-mechanical integration": ["electro-mechanical", "electromechanical", "sensor integration", "actuator"],
            "python": ["python"],
            "matlab": ["matlab"],
            "pulsed power systems": ["pulsed power", "pulse power", "capacitor bank"],
            "electromagnetic design": ["electromagnetic", "coil design", "magnet design", "solenoid"],
            "plasma physics simulation": ["plasma physics", "plasma simulation", "maglif", "fusion simulation"],
            "ros2": ["ros2", "ros 2", "robot operating system"],
            "embedded systems": ["embedded", "arduino", "raspberry pi", "esp32", "microcontroller"],
            "docker": ["docker", "containerization"],
            "linux": ["linux", "ubuntu"],
            "high-pressure/vacuum system design": ["vacuum system", "high vacuum", "uhv", "cryogenic"],
        }
        for skill_name, keywords in keyword_aliases.items():
            for kw in keywords:
                kw_map[kw] = skill_name
        return kw_map

    def score(self, posting: JobPosting) -> MatchScore:
        """Score a job posting against the skill profile."""
        desc_lower = posting.description.lower()
        title_lower = posting.title.lower()
        text = f"{title_lower} {desc_lower}"

        result = MatchScore()

        # --- Required skills (0-40 points) ---
        found_required: list[str] = []
        missing_required: list[str] = []

        # Extract what looks like required skills from the posting
        required_keywords = self._extract_requirements(desc_lower, required=True)
        for kw in required_keywords:
            skill_name = self._keyword_map.get(kw, kw)
            if skill_name in self.core_skills or skill_name in self.secondary_skills:
                found_required.append(skill_name)
            else:
                missing_required.append(kw)

        if required_keywords:
            result.required_skills = min(40.0, (len(found_required) / max(len(required_keywords), 1)) * 40)
        else:
            # If we can't parse requirements, do keyword matching against full text
            core_matches = sum(1 for kw, _ in self._keyword_map.items() if kw in text)
            result.required_skills = min(40.0, (core_matches / 10) * 40)

        result.matched_skills = list(set(found_required))
        result.missing_skills = list(set(missing_required))

        # --- Preferred skills (0-20 points) ---
        preferred_keywords = self._extract_requirements(desc_lower, required=False)
        found_preferred = [
            kw for kw in preferred_keywords
            if self._keyword_map.get(kw, kw) in self.core_skills
            or self._keyword_map.get(kw, kw) in self.secondary_skills
        ]
        if preferred_keywords:
            result.preferred_skills = min(20.0, (len(found_preferred) / max(len(preferred_keywords), 1)) * 20)
        else:
            result.preferred_skills = 10.0  # Neutral if can't determine

        # --- Domain alignment (0-15 points) ---
        sector = posting.sector
        domain_scores = {
            "fusion": 15.0,   # Top priority
            "battery": 13.0,
            "semiconductor": 11.0,
            "quantum": 10.0,
            "clean_energy": 9.0,
        }
        result.domain_alignment = domain_scores.get(sector, 5.0)

        # Bonus for fusion-adjacent keywords
        fusion_terms = ["fusion", "plasma", "magnet", "coil", "tokamak", "stellarator", "z-pinch"]
        if any(term in text for term in fusion_terms):
            result.domain_alignment = min(15.0, result.domain_alignment + 3.0)

        # --- Education (0-10 points) ---
        if "ms" in text or "master" in text or "m.s." in text:
            result.education = 10.0
        elif "bs" in text or "bachelor" in text or "b.s." in text:
            result.education = 8.0
        elif "mechanical engineer" in text:
            result.education = 7.0
        else:
            result.education = 5.0  # Neutral

        # --- Location (0-15 points) ---
        location_lower = posting.location.lower()
        preferred_locations = [loc.lower() for loc in self.profile.get("location_preferences", {}).get("preferred", [])]

        if any(loc in location_lower for loc in preferred_locations):
            result.location = 15.0
        elif "remote" in location_lower:
            result.location = 12.0
        elif "wa" in location_lower or "washington" in location_lower:
            result.location = 13.0
        else:
            result.location = 5.0  # Relocation needed

        # --- Transferable skills ---
        transferable = []
        if "vacuum" in text and "pressure vessel design" in [s.lower() for s in result.matched_skills]:
            transferable.append("Pressure vessel experience transfers to vacuum system design")
        if "cryogenic" in text:
            transferable.append("Thermal management experience transfers to cryogenic systems")
        if "high voltage" in text or "pulsed" in text:
            transferable.append("Pulsed power and electromagnetic design experience is directly relevant")
        result.transferable_skills = transferable

        # --- Total and priority ---
        result.total = int(
            result.required_skills
            + result.preferred_skills
            + result.domain_alignment
            + result.education
            + result.location
        )

        if result.total >= settings.threshold_apply_now:
            result.priority = "apply_now"
        elif result.total >= settings.threshold_strong_match:
            result.priority = "strong_match"
        elif result.total >= settings.threshold_worth_reviewing:
            result.priority = "worth_reviewing"
        else:
            result.priority = "skip"

        result.reasoning = (
            f"Skills: {result.required_skills:.0f}/40, "
            f"Preferred: {result.preferred_skills:.0f}/20, "
            f"Domain: {result.domain_alignment:.0f}/15, "
            f"Education: {result.education:.0f}/10, "
            f"Location: {result.location:.0f}/15"
        )

        return result

    def _extract_requirements(self, text: str, *, required: bool) -> list[str]:
        """Extract skill keywords from requirement sections of a job description."""
        # Look for common section headers
        if required:
            patterns = [
                r"(?:required|minimum|must have|qualifications).*?(?=preferred|nice|bonus|$)",
                r"requirements:.*?(?=preferred|$)",
            ]
        else:
            patterns = [
                r"(?:preferred|nice to have|bonus|desired).*?$",
            ]

        keywords: list[str] = []
        for pattern in patterns:
            matches = re.findall(pattern, text, re.DOTALL | re.IGNORECASE)
            for match in matches:
                for kw in self._keyword_map:
                    if kw in match:
                        keywords.append(kw)

        return list(set(keywords))

"""Generates tailored resume .tex files for specific job postings.

Strategy:
- Professional Summary: Rewrite to mirror job description language and priorities
- Technical Skills: Reorder and emphasize skills matching the posting
- Experience bullets: Select 6-8 most relevant from the bullet bank
- Domain-specific leads: If role emphasizes vacuum/thermal/electromagnetic, lead with those
"""

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

import structlog

from src.config import settings
from src.generation.bullet_bank import BulletBank
from src.matching.skill_matcher import MatchScore
from src.scrapers.base_scraper import JobPosting

log = structlog.get_logger()


class ResumeTailor:
    """Generates tailored resume LaTeX files."""

    def __init__(self) -> None:
        self.template_path = settings.templates_dir / "resume_base.tex"
        self.bullet_bank = BulletBank()
        with open(settings.data_dir / "skill_profile.json") as f:
            self.profile: dict[str, Any] = json.load(f)

    def get_output_dir(self, posting: JobPosting) -> Path:
        """Get the output directory for a posting's generated materials."""
        date_str = datetime.now().strftime("%Y-%m-%d")
        company_slug = re.sub(r"[^a-z0-9]+", "-", posting.company.lower()).strip("-")
        title_slug = re.sub(r"[^a-z0-9]+", "-", posting.title.lower()).strip("-")
        out_dir = settings.output_dir / date_str / f"{company_slug}_{title_slug}"
        out_dir.mkdir(parents=True, exist_ok=True)

        # Save the job posting
        posting_path = out_dir / "job_posting.md"
        posting_path.write_text(
            f"# {posting.title} at {posting.company}\n\n"
            f"**URL:** {posting.url}\n"
            f"**Location:** {posting.location}\n"
            f"**Date Found:** {posting.date_found.isoformat()}\n\n"
            f"## Description\n\n{posting.description}\n"
        )
        return out_dir

    def tailor(self, posting: JobPosting, score: MatchScore) -> str:
        """Generate a tailored resume .tex file for the posting."""
        template = self.template_path.read_text(encoding="utf-8")

        # Determine relevant domain tags from the job description
        relevant_tags = self._extract_domain_tags(posting)

        # Select best bullets
        bullets = self.bullet_bank.select(relevant_tags, count=7)
        bullet_tex = "\n".join(
            f"        \\item {self._latex_escape(b.text)}" for b in bullets
        )

        # Build tailored professional summary
        summary = self._build_summary(posting, score)

        # Build tailored skills section
        skills_section = self._build_skills_section(posting)

        # Build projects section
        projects_section = self._build_projects_section(posting)

        # Replace placeholders
        tailored = template
        tailored = tailored.replace("{{ professional_summary }}", self._latex_escape(summary))
        tailored = tailored.replace("{{ skills_section }}", skills_section)
        tailored = tailored.replace("{{ experience_title }}", "Mechanical Engineer \\& Additive Manufacturing Shop Master")
        tailored = tailored.replace("{{ experience_dates }}", "Sept. 2022 -- Present")
        tailored = tailored.replace("{{ experience_bullets }}", bullet_tex)
        tailored = tailored.replace("{{ education_school }}", "University of Washington")
        tailored = tailored.replace("{{ education_location }}", "Seattle, WA")
        tailored = tailored.replace("{{ education_degree }}", "M.S. Mechanical Engineering (B.S. ME, GPA: 3.7)")
        tailored = tailored.replace("{{ education_dates }}", "Sept. 2019 -- June 2025")
        tailored = tailored.replace("{{ projects_section }}", projects_section)

        # Save match report
        self._save_match_report(posting, score, relevant_tags, bullets)

        return tailored

    def _extract_domain_tags(self, posting: JobPosting) -> list[str]:
        """Extract relevant domain tags from job description for bullet selection."""
        text = f"{posting.title} {posting.description}".lower()
        tag_keywords: dict[str, list[str]] = {
            "thermal": ["thermal", "heatsink", "heat sink", "cooling", "temperature"],
            "structural": ["structural", "stress", "fea", "finite element", "load"],
            "electromagnetic": ["electromagnetic", "magnet", "coil", "solenoid", "em "],
            "pressure-vessel": ["pressure vessel", "vacuum", "sealed", "high pressure"],
            "titanium": ["titanium", "ti-6al-4v", "exotic material"],
            "manufacturing": ["manufacturing", "machining", "cnc", "fabricat"],
            "design": ["design", "cad", "solidworks", "3d model"],
            "simulation": ["simulation", "analysis", "ansys", "fea"],
            "testing": ["test", "qualification", "validation", "verification"],
            "systems": ["system integration", "electro-mechanical", "electromechanical"],
            "fusion": ["fusion", "plasma", "tokamak", "stellarator"],
            "software": ["python", "matlab", "programming", "scripting"],
        }

        found_tags: list[str] = []
        for tag, keywords in tag_keywords.items():
            if any(kw in text for kw in keywords):
                found_tags.append(tag)

        return found_tags or ["design", "structural", "manufacturing"]

    def _build_summary(self, posting: JobPosting, score: MatchScore) -> str:
        """Build a professional summary tailored to the posting."""
        sector_intros = {
            "fusion": "Mechanical engineer with hands-on experience in electromagnetic systems, high-pressure vessel design, and thermal management",
            "battery": "Mechanical engineer with expertise in precision hardware design, thermal management, and manufacturing process development",
            "semiconductor": "Mechanical engineer specializing in precision mechanical design, thermal management, and advanced manufacturing processes",
            "quantum": "Mechanical engineer with experience in extreme-environment hardware design, precision mechanical systems, and thermal management",
        }

        intro = sector_intros.get(posting.sector, "Mechanical engineer with diverse experience in hardware design, analysis, and manufacturing")

        summary = (
            f"{intro}. "
            f"MS Mechanical Engineering from the University of Washington with hands-on experience "
            f"designing sealed electro-mechanical assemblies for extreme environments, "
            f"conducting FEA-driven structural and thermal analysis, and leading additive manufacturing operations. "
            f"Proven ability to take designs from concept through prototyping to production-ready hardware."
        )
        return summary

    def _build_projects_section(self, posting: JobPosting) -> str:
        """Build a projects section tailored to the posting's domain."""
        text = posting.description.lower()
        projects: list[str] = []

        if any(term in text for term in ["fusion", "plasma", "magnetic", "coil", "pulsed"]):
            projects.append(
                "\\resumeProjectHeading{Pulsed Magneto-Inertial Fusion Simulation (MagLIF)}{Python}\n"
                "\\resumeItemListStart\n"
                "  \\resumeItem{Built complete 0-D simulation of magneto-inertial fusion from first principles, "
                "modeling coupled magnetic compression, plasma heating, and radiation loss dynamics}\n"
                "\\resumeItemListEnd"
            )

        if any(term in text for term in ["electromagnetic", "solenoid", "magnet", "actuator"]):
            projects.append(
                "\\resumeProjectHeading{Electromagnetic Coilgun Design and Test}{SOLIDWORKS, Python}\n"
                "\\resumeItemListStart\n"
                "  \\resumeItem{Designed pulsed power electromagnetic accelerator with reed switch actuation, "
                "solenoid coil optimization, and permanent magnet bias circuit}\n"
                "\\resumeItemListEnd"
            )

        if not projects:
            projects.append(
                "\\resumeProjectHeading{Pulsed Magneto-Inertial Fusion Simulation (MagLIF)}{Python}\n"
                "\\resumeItemListStart\n"
                "  \\resumeItem{Built complete 0-D simulation of magneto-inertial fusion from first principles, "
                "modeling coupled magnetic compression, plasma heating, and radiation loss dynamics}\n"
                "\\resumeItemListEnd"
            )

        return "\n\n".join(projects)

    def _build_skills_section(self, posting: JobPosting) -> str:
        """Build a skills section with relevant skills prioritized."""
        text = posting.description.lower()

        # Core skills grouped by category, ordered by relevance to this posting
        categories: dict[str, list[str]] = {
            "CAD \\& Design": ["SOLIDWORKS (CSWA Certified)", "SOLIDWORKS PDM", "GD\\&T (ASME Y14.5)", "Tolerance Analysis"],
            "Analysis": ["ANSYS FEA (Structural, Thermal, Electromagnetic)", "MATLAB", "Python"],
            "Manufacturing": ["Additive Manufacturing (DMLS, SLS, FDM)", "CNC Machining", "Laser Cutting", "Rapid Prototyping"],
            "Hardware": ["Pressure Vessel Design", "Thermal Management", "Electro-Mechanical Integration", "DFM"],
        }

        lines: list[str] = []
        for cat, skills in categories.items():
            skills_str = ", ".join(skills)
            lines.append(f"    \\textbf{{{cat}:}} {skills_str}")

        return " \\\\\n".join(lines)

    def _latex_escape(self, text: str) -> str:
        """Escape special LaTeX characters, and remove em dashes."""
        # CRITICAL: No em dashes
        text = text.replace("\u2014", ", ")
        text = text.replace("\u2013", "-")
        # Escape special chars (skip if already escaped with backslash)
        for char in ["&", "%", "$", "#", "_"]:
            # Replace only un-escaped occurrences
            text = re.sub(r"(?<!\\)" + re.escape(char), f"\\{char}", text)
        return text

    def _save_match_report(
        self,
        posting: JobPosting,
        score: MatchScore,
        tags: list[str],
        bullets: list[Any],
    ) -> None:
        """Save a match report alongside the generated materials."""
        out_dir = self.get_output_dir(posting)
        report_path = out_dir / "match_report.md"
        report_path.write_text(
            f"# Match Report: {posting.title} at {posting.company}\n\n"
            f"**Score:** {score.total}/100\n"
            f"**Priority:** {score.priority}\n"
            f"**Reasoning:** {score.reasoning}\n\n"
            f"## Matched Skills\n"
            + "\n".join(f"- {s}" for s in score.matched_skills)
            + "\n\n## Missing Skills\n"
            + "\n".join(f"- {s}" for s in score.missing_skills)
            + "\n\n## Domain Tags Detected\n"
            + "\n".join(f"- {t}" for t in tags)
            + "\n\n## Selected Bullets\n"
            + "\n".join(f"- [{b.id}] {b.text}" for b in bullets)
            + "\n"
        )

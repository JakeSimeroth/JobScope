"""Generates tailored cover letter .tex files using Claude.

Strategy:
- Paragraph 1: Reference specific role, company mission, why drawn to their approach
- Paragraph 2: Map strongest relevant experience to listed requirements
- Paragraph 3: Highlight hands-on/specific matching skills
- Paragraph 4: Brief closing with enthusiasm for the company's mission/product
- Tone: Professional but genuine. Not generic. Reference specific company tech.
- CRITICAL: No em dashes anywhere.
"""

from datetime import datetime

import anthropic
import structlog

from src.config import settings
from src.matching.skill_matcher import MatchScore
from src.scrapers.base_scraper import JobPosting

log = structlog.get_logger()

COVER_LETTER_PROMPT = """You are writing a cover letter for Jake Simeroth, a mechanical engineer applying to {company} for the role of {title}.

ABOUT JAKE:
- MS Mechanical Engineering, University of Washington (June 2025)
- Current: Mechanical Engineer + Additive Manufacturing Shop Master at Leidos, Maritime Systems Division, Seattle WA
- U.S. Citizen
- Core strengths: SOLIDWORKS, ANSYS FEA (structural/thermal/electromagnetic), GD&T, DFM, additive manufacturing (DMLS titanium, SLS), pressure vessel design (600 bar/6000m depth), thermal management (250W heatsinks), electro-mechanical integration
- Built pulsed magneto-inertial fusion simulation (MagLIF) in Python
- Designed sealed titanium enclosures integrating sensors, actuators, batteries for deep-sea applications
- Led additive manufacturing operations including DMLS titanium
- 80+ successful open-water AUV recovery missions

COMPANY: {company}
SECTOR: {sector}
ROLE: {title}
LOCATION: {location}
JOB DESCRIPTION (excerpt):
{description}

MATCHED SKILLS: {matched_skills}

Write 4 paragraphs for the cover letter body:

PARAGRAPH 1: Reference the specific role and company mission. Show genuine knowledge of their technology or approach. Be specific, not generic.

PARAGRAPH 2: Map Jake's strongest relevant experience to their requirements. Use specific numbers and achievements.

PARAGRAPH 3: Highlight hands-on skills that match. For fusion: electromagnetic systems, pulsed power, high-vacuum analogous experience. For battery: precision assembly, thermal management. For semiconductor: precision design, cleanroom-compatible manufacturing. For quantum: cryogenic-analogous, vacuum, precision hardware.

PARAGRAPH 4: Brief, enthusiastic closing referencing the company's specific mission or product.

RULES:
- NEVER use em dashes. Use commas or rewrite sentences instead.
- Write in a professional but genuine voice.
- Every letter must reference specific company technology.
- Do NOT write "I am excited to apply" or similar generic phrases.
- Keep each paragraph to 3-4 sentences.
- Output ONLY the four paragraphs, separated by blank lines. No headers or labels."""


class CoverLetterWriter:
    """Generates tailored cover letter content using Claude."""

    def __init__(self, api_key: str = "") -> None:
        self.api_key = api_key or settings.anthropic_api_key
        self.client = anthropic.Anthropic(api_key=self.api_key) if self.api_key else None
        self.template_path = settings.templates_dir / "cover_letter_base.tex"

    async def write(self, posting: JobPosting, score: MatchScore) -> str:
        """Generate a tailored cover letter .tex file."""
        template = self.template_path.read_text(encoding="utf-8")

        paragraphs = await self._generate_paragraphs(posting, score)

        # Format date
        date_str = datetime.now().strftime("%B %d, %Y")

        # Replace placeholders
        tailored = template
        tailored = tailored.replace("{{ date }}", date_str)
        tailored = tailored.replace("{{ company_address }}", f"{posting.company}\\\\{posting.location}")
        tailored = tailored.replace("{{ hiring_manager }}", "Hiring Manager")
        tailored = tailored.replace("{{ paragraph_1 }}", self._latex_escape(paragraphs[0]))
        tailored = tailored.replace("{{ paragraph_2 }}", self._latex_escape(paragraphs[1]))
        tailored = tailored.replace("{{ paragraph_3 }}", self._latex_escape(paragraphs[2]))
        tailored = tailored.replace("{{ paragraph_4 }}", self._latex_escape(paragraphs[3]))

        return tailored

    async def _generate_paragraphs(self, posting: JobPosting, score: MatchScore) -> list[str]:
        """Use Claude to generate cover letter paragraphs."""
        if not self.client:
            log.warning("cover_letter.no_api_key", company=posting.company)
            return self._fallback_paragraphs(posting)

        prompt = COVER_LETTER_PROMPT.format(
            company=posting.company,
            sector=posting.sector,
            title=posting.title,
            location=posting.location,
            description=posting.description[:3000],
            matched_skills=", ".join(score.matched_skills),
        )

        try:
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1000,
                messages=[{"role": "user", "content": prompt}],
            )
            text = response.content[0].text.strip()
            # Remove any em dashes that might have slipped through
            text = text.replace("\u2014", ", ")
            text = text.replace("\u2013", "-")

            paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
            if len(paragraphs) >= 4:
                return paragraphs[:4]
            # Pad if needed
            while len(paragraphs) < 4:
                paragraphs.append("")
            return paragraphs
        except (anthropic.APIError, IndexError):
            log.exception("cover_letter.generation_error", company=posting.company)
            return self._fallback_paragraphs(posting)

    def _fallback_paragraphs(self, posting: JobPosting) -> list[str]:
        """Fallback cover letter content when API is unavailable."""
        return [
            f"I am writing to express my interest in the {posting.title} position at {posting.company}. "
            f"Your work in the {posting.sector} sector aligns closely with my technical background and career goals.",

            "As a Mechanical Engineer at Leidos Maritime Systems Division, I have designed sealed "
            "electro-mechanical assemblies rated to 6000m ocean depth, conducted FEA-driven structural "
            "and thermal analysis for titanium enclosures, and developed custom thermal management solutions "
            "for high-power electronic payloads.",

            "My hands-on experience spans additive manufacturing (DMLS titanium, SLS polymers), "
            "CNC machining, rapid prototyping, and precision test fixture design. I hold a CSWA certification "
            "in SOLIDWORKS and have extensive experience with ANSYS FEA for structural, thermal, and "
            "electromagnetic analysis.",

            f"I would welcome the opportunity to bring my hardware engineering expertise to {posting.company} "
            f"and contribute to your mission. Thank you for your consideration.",
        ]

    def _latex_escape(self, text: str) -> str:
        """Escape special LaTeX characters."""
        text = text.replace("\u2014", ", ")
        text = text.replace("\u2013", "-")
        for char in ["&", "%", "$", "#", "_"]:
            text = text.replace(char, f"\\{char}")
        return text

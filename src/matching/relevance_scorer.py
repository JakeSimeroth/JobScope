"""LLM-based relevance scoring using Claude Sonnet.

Supplements the rule-based SkillMatcher with nuanced understanding
of transferable skills, role fit, and job description analysis.
"""

import anthropic
import structlog

from src.matching.skill_matcher import MatchScore
from src.scrapers.base_scraper import JobPosting

log = structlog.get_logger()

SCORING_PROMPT = """You are a technical recruiter evaluating job fit for a mechanical engineer.

CANDIDATE PROFILE:
- MS Mechanical Engineering, University of Washington
- Current: Mechanical Engineer at Leidos, Maritime Systems Division + Additive Manufacturing Shop Master
- Core strengths: SOLIDWORKS, ANSYS FEA, GD&T, DFM, additive manufacturing (DMLS titanium, SLS), pressure vessel design (600 bar), thermal management, electro-mechanical integration
- Secondary: pulsed power systems, electromagnetic design, plasma physics simulation, Python, embedded systems
- Deep-sea pressure vessel experience transfers to vacuum systems, cryogenics, and extreme-environment hardware
- 3+ years of directly relevant experience can qualify for roles asking 5+ if the match is strong

JOB POSTING:
Company: {company}
Title: {title}
Description:
{description}

PRELIMINARY SCORE: {preliminary_score}/100
Matched skills: {matched_skills}
Missing skills: {missing_skills}

Rate this job's fit on a scale of 0-100. Consider:
1. How well the candidate's skills match the requirements (not just keyword matching, but transferable skills)
2. Whether the experience level is appropriate (be generous with years if skills match)
3. Domain alignment (fusion, battery, semiconductor, quantum are target sectors)
4. Growth potential and career trajectory fit

Respond with ONLY a number between 0 and 100."""


class RelevanceScorer:
    """Uses Claude Sonnet for nuanced job relevance scoring."""

    def __init__(self, api_key: str) -> None:
        self.client = anthropic.Anthropic(api_key=api_key) if api_key else None

    async def score(self, posting: JobPosting, preliminary: MatchScore) -> int:
        """Get an LLM-based relevance score for a posting."""
        if not self.client:
            log.warning("relevance_scorer.no_api_key")
            return preliminary.total

        prompt = SCORING_PROMPT.format(
            company=posting.company,
            title=posting.title,
            description=posting.description[:3000],
            preliminary_score=preliminary.total,
            matched_skills=", ".join(preliminary.matched_skills),
            missing_skills=", ".join(preliminary.missing_skills),
        )

        try:
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=10,
                messages=[{"role": "user", "content": prompt}],
            )
            score_text = response.content[0].text.strip()
            return max(0, min(100, int(score_text)))
        except (ValueError, IndexError, anthropic.APIError):
            log.exception("relevance_scorer.error", company=posting.company)
            return preliminary.total

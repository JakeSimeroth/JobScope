"""Job Analyst Agent: Evaluates job postings for fit.

Role: Senior Technical Recruiter
Goal: Evaluate job postings for fit against Jake's skill profile and career goals.
"""

from crewai import Agent, Task
from pydantic import BaseModel

from src.matching.skill_matcher import MatchScore, SkillMatcher
from src.scrapers.base_scraper import JobPosting


class JobAnalysis(BaseModel):
    """Output of the Job Analyst agent."""

    job_id: str
    company: str
    title: str
    match_score: int
    skill_gaps: list[str]
    transferable_skills: list[str]
    priority: str
    reasoning: str


def create_job_analyst() -> Agent:
    """Create the Job Analyst CrewAI agent."""
    return Agent(
        role="Senior Technical Recruiter",
        goal=(
            "Evaluate job postings for fit against Jake Simeroth's skill profile "
            "and career goals. Determine which roles are worth applying to."
        ),
        backstory=(
            "You are a technical recruiter who specializes in placing mechanical "
            "engineers at hardware startups. You understand the difference between "
            "'nice to have' and 'must have' requirements. You know that Jake's "
            "deep-sea pressure vessel experience translates directly to vacuum systems, "
            "cryogenics, and any extreme-environment hardware role. You understand that "
            "3+ years of experience can qualify for roles asking for 5+ years if the "
            "experience is directly relevant."
        ),
        verbose=True,
        allow_delegation=False,
    )


def create_analysis_task(agent: Agent, posting: JobPosting) -> Task:
    """Create a task for the analyst to evaluate a posting."""
    return Task(
        description=(
            f"Evaluate this job posting for fit:\n"
            f"Company: {posting.company}\n"
            f"Title: {posting.title}\n"
            f"Location: {posting.location}\n"
            f"Description: {posting.description[:2000]}\n\n"
            f"Score the posting and determine priority (apply_now / strong_match / "
            f"worth_reviewing / skip). Identify skill gaps and transferable skills."
        ),
        agent=agent,
        expected_output="JSON with match_score, skill_gaps, transferable_skills, priority, reasoning",
    )

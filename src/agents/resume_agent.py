"""Resume Tailoring Agent: Produces tailored resumes.

Role: Professional Resume Writer
Goal: Maximize ATS keyword matching and human reviewer impact.
"""

from crewai import Agent, Task

from src.matching.skill_matcher import MatchScore
from src.scrapers.base_scraper import JobPosting


def create_resume_agent() -> Agent:
    """Create the Resume Tailoring CrewAI agent."""
    return Agent(
        role="Professional Resume Writer",
        goal=(
            "Produce a tailored resume that maximizes ATS keyword matching and "
            "human reviewer impact for each specific job posting."
        ),
        backstory=(
            "You are an expert resume writer who has placed hundreds of engineers "
            "at top hardware startups. You know that the professional summary is "
            "the most-read section and must mirror the job description's language. "
            "You maintain a bank of bullet point variants and select the optimal "
            "combination for each role. You NEVER use em dashes. You write concise, "
            "quantified achievement statements."
        ),
        verbose=True,
        allow_delegation=False,
    )


def create_tailoring_task(
    agent: Agent,
    posting: JobPosting,
    score: MatchScore,
) -> Task:
    """Create a task for the resume agent to tailor a resume."""
    return Task(
        description=(
            f"Tailor Jake's resume for this role:\n"
            f"Company: {posting.company}\n"
            f"Title: {posting.title}\n"
            f"Matched skills: {', '.join(score.matched_skills)}\n"
            f"Missing skills: {', '.join(score.missing_skills)}\n"
            f"Description excerpt: {posting.description[:1500]}\n\n"
            f"Select the best 6-8 bullet points from the bank, rewrite the "
            f"professional summary to mirror job description language, and "
            f"reorder skills to prioritize matches. NEVER use em dashes."
        ),
        agent=agent,
        expected_output="Tailored resume sections with match notes explaining changes",
    )

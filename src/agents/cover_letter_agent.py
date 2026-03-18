"""Cover Letter Agent: Writes compelling, specific cover letters.

Role: Technical Writing Specialist
Goal: Demonstrate genuine knowledge of the company's technology.
"""

from crewai import Agent, Task

from src.matching.skill_matcher import MatchScore
from src.scrapers.base_scraper import JobPosting


def create_cover_letter_agent() -> Agent:
    """Create the Cover Letter CrewAI agent."""
    return Agent(
        role="Technical Writing Specialist",
        goal=(
            "Write compelling, specific cover letters that demonstrate genuine "
            "knowledge of the company's technology and clear alignment between "
            "Jake's experience and the role."
        ),
        backstory=(
            "You write cover letters that hiring managers actually want to read. "
            "You NEVER write generic 'I am excited to apply' letters. Every letter "
            "must reference specific company technology, recent milestones, or "
            "technical challenges. You understand fusion approaches (FRC, Z-pinch, "
            "tokamak, ICF), battery chemistry (silicon anode, solid-state), "
            "semiconductor processes, and quantum hardware well enough to write "
            "intelligently about them. You NEVER use em dashes. You write in a "
            "professional but genuine voice."
        ),
        verbose=True,
        allow_delegation=False,
    )


def create_cover_letter_task(
    agent: Agent,
    posting: JobPosting,
    score: MatchScore,
) -> Task:
    """Create a task for the cover letter agent."""
    return Task(
        description=(
            f"Write a cover letter for Jake applying to {posting.company} "
            f"for the {posting.title} role in {posting.location}.\n"
            f"Sector: {posting.sector}\n"
            f"Matched skills: {', '.join(score.matched_skills)}\n"
            f"Job description: {posting.description[:2000]}\n\n"
            f"Write 4 paragraphs:\n"
            f"1. Reference specific role, company mission, their approach\n"
            f"2. Map strongest experience to their requirements\n"
            f"3. Highlight hands-on skills that match the domain\n"
            f"4. Brief closing with enthusiasm for their specific mission\n"
            f"NEVER use em dashes. Reference specific company technology."
        ),
        agent=agent,
        expected_output="Four cover letter paragraphs",
    )

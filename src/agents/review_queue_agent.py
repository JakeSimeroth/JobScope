"""Review Queue Agent: Prioritizes applications for review.

Role: Career Strategy Advisor
Goal: Prioritize which applications Jake should review first.
"""

from crewai import Agent, Task

from src.matching.skill_matcher import MatchScore
from src.scrapers.base_scraper import JobPosting


def create_review_queue_agent() -> Agent:
    """Create the Review Queue CrewAI agent."""
    return Agent(
        role="Career Strategy Advisor",
        goal=(
            "Prioritize which applications Jake should review first based on "
            "role fit, company stage, location preference, and application "
            "deadline urgency."
        ),
        backstory=(
            "You understand Jake's priorities: fusion energy is the dream, but "
            "battery tech and semiconductor roles in the Seattle/WA cluster "
            "(Group14, Sila, IonQ Seattle) are highly attractive due to no "
            "relocation. You factor in company funding stage, growth trajectory, "
            "and whether the role is a strong skills match vs a stretch."
        ),
        verbose=True,
        allow_delegation=False,
    )


def create_prioritization_task(
    agent: Agent,
    matches: list[tuple[JobPosting, MatchScore]],
) -> Task:
    """Create a task to prioritize a batch of matches."""
    match_descriptions = []
    for posting, score in matches:
        match_descriptions.append(
            f"- {posting.company} | {posting.title} | {posting.location} | "
            f"Score: {score.total} | Sector: {posting.sector}"
        )

    return Task(
        description=(
            f"Prioritize these {len(matches)} job matches for Jake's review:\n\n"
            + "\n".join(match_descriptions)
            + "\n\nRank the top 5 with a 2-sentence justification each. Consider:\n"
            "- Fusion energy roles get highest priority\n"
            "- Seattle/WA roles avoid relocation\n"
            "- Score reflects skills match\n"
            "- Company stage and growth trajectory matter"
        ),
        agent=agent,
        expected_output="Prioritized list of top 5 applications with justifications",
    )

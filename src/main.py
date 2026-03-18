"""JobScope entry point."""

import asyncio
import sys

import structlog

from src.config import settings
from src.scrapers import run_all_scrapers
from src.matching.skill_matcher import SkillMatcher
from src.matching.company_filter import CompanyFilter
from src.matching.relevance_scorer import RelevanceScorer
from src.generation.resume_tailor import ResumeTailor
from src.generation.cover_letter_writer import CoverLetterWriter
from src.generation.latex_compiler import LatexCompiler
from src.tracking.tracker import ApplicationTracker
from src.notifications.telegram_bot import TelegramNotifier

log = structlog.get_logger()


async def run_pipeline() -> None:
    """Execute the full job search pipeline."""
    log.info("pipeline.start")

    # 1. Scrape all target companies
    log.info("pipeline.scraping")
    postings = await run_all_scrapers()
    log.info("pipeline.scraping.done", count=len(postings))

    # 2. Filter to target companies only
    company_filter = CompanyFilter()
    postings = company_filter.filter(postings)
    log.info("pipeline.filtered", count=len(postings))

    # 3. Deduplicate
    tracker = ApplicationTracker(settings.database_url)
    postings = await tracker.deduplicate(postings)
    log.info("pipeline.deduplicated", count=len(postings))

    # 4. Score each posting
    matcher = SkillMatcher()
    scorer = RelevanceScorer(api_key=settings.anthropic_api_key)
    scored_postings = []
    for posting in postings:
        score = matcher.score(posting)
        if score.total >= settings.threshold_worth_reviewing:
            llm_score = await scorer.score(posting, score)
            score.total = (score.total + llm_score) // 2
        scored_postings.append((posting, score))

    # 5. Generate materials for high-scoring matches
    tailor = ResumeTailor()
    cover_writer = CoverLetterWriter(api_key=settings.anthropic_api_key)
    compiler = LatexCompiler(compiler=settings.latex_compiler)
    notifier = TelegramNotifier(
        bot_token=settings.telegram_bot_token,
        chat_id=settings.telegram_chat_id,
    )

    matches = []
    for posting, score in scored_postings:
        if score.total >= settings.threshold_strong_match:
            log.info(
                "pipeline.generating",
                company=posting.company,
                title=posting.title,
                score=score.total,
            )
            output_dir = tailor.get_output_dir(posting)
            resume_tex = tailor.tailor(posting, score)
            cover_tex = await cover_writer.write(posting, score)

            resume_pdf = compiler.compile(resume_tex, output_dir / "resume_tailored.tex")
            cover_pdf = compiler.compile(cover_tex, output_dir / "cover_letter.tex")

            await tracker.record(posting, score, output_dir)
            matches.append((posting, score))

    # 6. Notify
    if matches:
        await notifier.send_matches(matches)
    log.info("pipeline.complete", total_matches=len(matches))


def main() -> None:
    """CLI entry point."""
    structlog.configure(
        processors=[
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.dev.ConsoleRenderer(),
        ]
    )
    asyncio.run(run_pipeline())


if __name__ == "__main__":
    main()

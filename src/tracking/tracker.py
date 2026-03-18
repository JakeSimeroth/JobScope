"""Track application lifecycle and manage job posting state."""

from pathlib import Path

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from src.matching.skill_matcher import MatchScore
from src.scrapers.base_scraper import JobPosting
from src.tracking.models import Application, Base, JobPostingRecord, JobStatus

log = structlog.get_logger()


class ApplicationTracker:
    """Manages job posting and application state in the database."""

    def __init__(self, database_url: str) -> None:
        self.engine = create_async_engine(database_url)

    async def init_db(self) -> None:
        """Create all database tables."""
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    async def deduplicate(self, postings: list[JobPosting]) -> list[JobPosting]:
        """Filter out postings that have already been seen."""
        if not postings:
            return []

        async with AsyncSession(self.engine) as session:
            result = await session.execute(
                select(JobPostingRecord.external_id)
            )
            seen_ids = {row[0] for row in result.all()}

        new_postings = [p for p in postings if p.id not in seen_ids]
        log.info(
            "tracker.deduplicate",
            total=len(postings),
            new=len(new_postings),
            skipped=len(postings) - len(new_postings),
        )
        return new_postings

    async def record(
        self,
        posting: JobPosting,
        score: MatchScore,
        output_dir: Path,
    ) -> None:
        """Record a new job posting and generated application."""
        async with AsyncSession(self.engine) as session:
            async with session.begin():
                record = JobPostingRecord(
                    external_id=posting.id,
                    company_id=0,  # Will be resolved via company slug
                    title=posting.title,
                    description=posting.description[:5000],
                    url=posting.url,
                    location=posting.location,
                    date_posted=posting.date_posted,
                    match_score=score.total,
                    status=JobStatus.REVIEWING.value,
                )
                session.add(record)
                await session.flush()

                app = Application(
                    posting_id=record.id,
                    resume_path=str(output_dir / "resume_tailored.pdf"),
                    cover_letter_path=str(output_dir / "cover_letter.pdf"),
                )
                session.add(app)

        log.info(
            "tracker.recorded",
            company=posting.company,
            title=posting.title,
            score=score.total,
        )

    async def get_pending_reviews(self) -> list[JobPostingRecord]:
        """Get all postings pending review, ordered by score."""
        async with AsyncSession(self.engine) as session:
            result = await session.execute(
                select(JobPostingRecord)
                .where(JobPostingRecord.status == JobStatus.REVIEWING.value)
                .order_by(JobPostingRecord.match_score.desc())
            )
            return list(result.scalars().all())

    async def update_status(self, posting_id: int, status: JobStatus) -> None:
        """Update the status of a job posting."""
        async with AsyncSession(self.engine) as session:
            async with session.begin():
                result = await session.execute(
                    select(JobPostingRecord).where(JobPostingRecord.id == posting_id)
                )
                record = result.scalar_one_or_none()
                if record:
                    record.status = status.value

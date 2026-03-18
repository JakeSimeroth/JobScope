"""One-time backfill scan of all target companies.

Runs the full JobScope pipeline (scrape, match, generate, notify) with
additional logging so progress is visible during the initial bulk import.

Usage:
    python scripts/backfill_jobs.py
"""

import asyncio
import sys
import time
from pathlib import Path

# Ensure project root is on sys.path so `src` is importable.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import structlog

from src.main import run_pipeline

log = structlog.get_logger()


async def backfill() -> None:
    """Execute the full pipeline as a one-time backfill."""
    structlog.configure(
        processors=[
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.dev.ConsoleRenderer(),
        ]
    )

    log.info("backfill.start", msg="Starting one-time backfill of all target companies")
    start = time.monotonic()

    try:
        await run_pipeline()
    except Exception:
        log.exception("backfill.failed")
        sys.exit(1)

    elapsed = time.monotonic() - start
    log.info("backfill.complete", elapsed_seconds=round(elapsed, 1))


if __name__ == "__main__":
    asyncio.run(backfill())

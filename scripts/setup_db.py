"""Initialize the PostgreSQL database.

Creates all tables defined in the SQLAlchemy models. Safe to run
multiple times -- existing tables are left untouched.

Usage:
    python scripts/setup_db.py
"""

import asyncio
import sys
from pathlib import Path

# Ensure project root is on sys.path so `src` is importable.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy.ext.asyncio import create_async_engine

from src.config import settings
from src.tracking.models import Base


async def setup_database() -> None:
    """Create all tables that don't already exist."""
    engine = create_async_engine(settings.database_url, echo=True)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    await engine.dispose()
    print("Database setup complete -- all tables created.")


if __name__ == "__main__":
    asyncio.run(setup_database())

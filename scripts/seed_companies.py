"""Seed the companies table from data/companies.json.

Reads the JSON file, extracts the list under the "companies" key, and
upserts every entry into the database using the Company model.

Usage:
    python scripts/seed_companies.py
"""

import asyncio
import json
import sys
from pathlib import Path

# Ensure project root is on sys.path so `src` is importable.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from src.config import settings
from src.tracking.models import Base, Company


async def seed_companies() -> None:
    """Load companies.json and insert rows into the companies table."""
    json_path = settings.data_dir / "companies.json"
    if not json_path.exists():
        print(f"ERROR: {json_path} not found.")
        sys.exit(1)

    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    companies_data = data["companies"]
    print(f"Found {len(companies_data)} companies in {json_path}")

    engine = create_async_engine(settings.database_url, echo=False)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    inserted = 0
    skipped = 0

    async with async_session() as session:
        for entry in companies_data:
            # Check whether this company already exists by slug.
            slug = entry["id"]
            result = await session.execute(
                select(Company).where(Company.slug == slug)
            )
            existing = result.scalar_one_or_none()

            if existing is not None:
                skipped += 1
                continue

            company = Company(
                slug=slug,
                name=entry["name"],
                sector=entry["sector"],
                ats_type=entry.get("ats_type", ""),
                careers_url=entry.get("careers_url") or "",
                priority_tier=entry.get("priority_tier", 3),
            )
            session.add(company)
            inserted += 1

        await session.commit()

    await engine.dispose()
    print(f"Seeding complete: {inserted} inserted, {skipped} already existed.")


if __name__ == "__main__":
    asyncio.run(seed_companies())

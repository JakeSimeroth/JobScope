"""Manages the bank of resume bullet point variants.

Each bullet is tagged by domain (thermal, structural, electromagnetic, etc.)
so the resume tailor can select the most relevant ones for each role.
"""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from src.config import settings


@dataclass
class Bullet:
    """A single resume bullet point variant."""

    id: str
    text: str
    tags: list[str]
    strength: str  # "primary" or "secondary"


class BulletBank:
    """Manages and selects resume bullet points based on job relevance."""

    def __init__(self, bank_path: Path | None = None) -> None:
        path = bank_path or (settings.data_dir / "bullet_bank.json")
        with open(path) as f:
            data: dict[str, Any] = json.load(f)
        self.bullets = [
            Bullet(
                id=b["id"],
                text=b["text"],
                tags=b["tags"],
                strength=b.get("strength", "primary"),
            )
            for b in data.get("bullets", [])
        ]

    def select(
        self,
        relevant_tags: list[str],
        count: int = 7,
        *,
        prefer_primary: bool = True,
    ) -> list[Bullet]:
        """Select the most relevant bullets for a given set of domain tags.

        Args:
            relevant_tags: Tags that match the job posting requirements.
            count: Number of bullets to select (default 7).
            prefer_primary: Whether to prefer primary-strength bullets.

        Returns:
            List of selected bullets, ordered by relevance.
        """
        tag_set = set(t.lower() for t in relevant_tags)

        scored: list[tuple[float, Bullet]] = []
        for bullet in self.bullets:
            bullet_tags = set(t.lower() for t in bullet.tags)
            overlap = len(bullet_tags & tag_set)
            # Score: overlap count + bonus for primary strength
            score = overlap * 2.0
            if prefer_primary and bullet.strength == "primary":
                score += 1.0
            scored.append((score, bullet))

        # Sort by score descending, take top N
        scored.sort(key=lambda x: x[0], reverse=True)
        return [bullet for _, bullet in scored[:count]]

    def get_by_tags(self, tags: list[str]) -> list[Bullet]:
        """Get all bullets matching any of the given tags."""
        tag_set = set(t.lower() for t in tags)
        return [
            b for b in self.bullets
            if set(t.lower() for t in b.tags) & tag_set
        ]

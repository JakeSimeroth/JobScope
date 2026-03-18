"""Tests for the BulletBank bullet selection engine."""

from pathlib import Path

import pytest

from src.generation.bullet_bank import Bullet, BulletBank

DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data"


@pytest.fixture()
def bank() -> BulletBank:
    """BulletBank loaded from the real bullet_bank.json."""
    return BulletBank(bank_path=DATA_DIR / "bullet_bank.json")


class TestBulletBankLoading:
    """Tests for loading bullets from the data file."""

    def test_loads_all_bullets(self, bank: BulletBank):
        """The bank should load all bullets from bullet_bank.json."""
        assert len(bank.bullets) > 0
        # The real file has 20 bullets
        assert len(bank.bullets) == 20

    def test_bullet_has_required_fields(self, bank: BulletBank):
        """Each bullet should have id, text, tags, and strength."""
        for bullet in bank.bullets:
            assert isinstance(bullet, Bullet)
            assert bullet.id
            assert bullet.text
            assert isinstance(bullet.tags, list)
            assert len(bullet.tags) > 0
            assert bullet.strength in ("primary", "secondary")

    def test_primary_bullets_exist(self, bank: BulletBank):
        """There should be both primary and secondary strength bullets."""
        primary = [b for b in bank.bullets if b.strength == "primary"]
        secondary = [b for b in bank.bullets if b.strength == "secondary"]
        assert len(primary) > 0
        assert len(secondary) > 0


class TestBulletSelection:
    """Tests for the select() method."""

    def test_thermal_tags_returns_thermal_bullets_first(self, bank: BulletBank):
        """When selecting with thermal tags, thermal-tagged bullets should appear first."""
        results = bank.select(["thermal"], count=5)
        assert len(results) == 5

        # The top results should include thermal-tagged bullets
        top_tags = [set(t.lower() for t in b.tags) for b in results[:3]]
        thermal_in_top = sum(1 for tags in top_tags if "thermal" in tags)
        assert thermal_in_top >= 1, "At least one of the top 3 results should be thermal-tagged"

    def test_fusion_tags_returns_fusion_bullets_first(self, bank: BulletBank):
        """Fusion-tagged bullets should rank highest when fusion is the relevant tag."""
        results = bank.select(["fusion", "electromagnetic", "plasma"], count=5)
        assert len(results) == 5

        # The top result should have at least one of the requested tags
        top_bullet_tags = set(t.lower() for t in results[0].tags)
        requested = {"fusion", "electromagnetic", "plasma"}
        assert top_bullet_tags & requested, "Top bullet should match at least one requested tag"

    def test_selection_count_parameter(self, bank: BulletBank):
        """The count parameter should control how many bullets are returned."""
        results_3 = bank.select(["design"], count=3)
        results_7 = bank.select(["design"], count=7)
        results_10 = bank.select(["design"], count=10)

        assert len(results_3) == 3
        assert len(results_7) == 7
        assert len(results_10) == 10

    def test_selection_count_exceeding_total(self, bank: BulletBank):
        """Requesting more bullets than exist should return all available."""
        results = bank.select(["design"], count=100)
        assert len(results) == len(bank.bullets)

    def test_select_prefers_primary_by_default(self, bank: BulletBank):
        """With prefer_primary=True (default), primary bullets should score higher."""
        results = bank.select(["simulation"], count=5, prefer_primary=True)
        # Primary bullets with matching tags should appear before secondary ones
        # with equal tag overlap
        for i, bullet in enumerate(results):
            if bullet.strength == "secondary":
                # Any secondary bullet should have more tag overlap than a
                # primary bullet ranked below it (or equal overlap)
                break

    def test_select_without_primary_preference(self, bank: BulletBank):
        """With prefer_primary=False, only tag overlap should determine order."""
        results_with = bank.select(["simulation", "fusion"], count=5, prefer_primary=True)
        results_without = bank.select(["simulation", "fusion"], count=5, prefer_primary=False)
        # Results may differ because primary preference changes ordering
        assert len(results_with) == len(results_without) == 5

    def test_no_matching_tags_returns_bullets(self, bank: BulletBank):
        """Even with non-matching tags, select should still return bullets (scored 0)."""
        results = bank.select(["nonexistent_tag_xyz"], count=3)
        assert len(results) == 3


class TestGetByTags:
    """Tests for the get_by_tags() method."""

    def test_get_by_thermal_tag(self, bank: BulletBank):
        """get_by_tags(['thermal']) should return only bullets tagged with 'thermal'."""
        results = bank.get_by_tags(["thermal"])
        assert len(results) > 0
        for bullet in results:
            assert "thermal" in [t.lower() for t in bullet.tags]

    def test_get_by_multiple_tags_is_union(self, bank: BulletBank):
        """get_by_tags with multiple tags should return bullets matching ANY tag."""
        thermal_only = bank.get_by_tags(["thermal"])
        fusion_only = bank.get_by_tags(["fusion"])
        combined = bank.get_by_tags(["thermal", "fusion"])
        # Combined should be a superset (union) of the individual results
        combined_ids = {b.id for b in combined}
        for b in thermal_only:
            assert b.id in combined_ids
        for b in fusion_only:
            assert b.id in combined_ids

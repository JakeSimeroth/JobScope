"""Telegram notifications for new matches and daily digests."""

import httpx
import structlog

from src.matching.skill_matcher import MatchScore
from src.scrapers.base_scraper import JobPosting

log = structlog.get_logger()

TELEGRAM_API = "https://api.telegram.org/bot{token}/sendMessage"


class TelegramNotifier:
    """Send job match notifications via Telegram."""

    def __init__(self, bot_token: str, chat_id: str) -> None:
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.enabled = bool(bot_token and chat_id)

    async def send_matches(self, matches: list[tuple[JobPosting, MatchScore]]) -> None:
        """Send a notification for each new match."""
        if not self.enabled:
            log.warning("telegram.disabled", reason="missing bot_token or chat_id")
            return

        for posting, score in matches:
            message = self._format_match(posting, score)
            await self._send(message)

    async def send_daily_digest(
        self,
        new_postings: int,
        matches_generated: int,
        top_match: tuple[JobPosting, MatchScore] | None,
        pending_reviews: int,
        applied_this_week: int,
    ) -> None:
        """Send the daily digest summary."""
        if not self.enabled:
            return

        from datetime import datetime

        date_str = datetime.now().strftime("%B %d, %Y")
        lines = [
            f"JOBSCOPE DAILY DIGEST - {date_str}",
            "",
            f"New postings found: {new_postings}",
            f"Matches generated: {matches_generated}",
        ]
        if top_match:
            posting, score = top_match
            lines.append(f"Top priority: {posting.company} - {posting.title} (Score: {score.total})")
        lines.extend([
            f"Applications pending review: {pending_reviews}",
            f"Applied this week: {applied_this_week}",
        ])

        await self._send("\n".join(lines))

    def _format_match(self, posting: JobPosting, score: MatchScore) -> str:
        """Format a match notification message."""
        priority_label = score.priority.upper().replace("_", " ")
        matched = ", ".join(score.matched_skills[:5]) if score.matched_skills else "N/A"
        gaps = ", ".join(score.missing_skills[:3]) if score.missing_skills else "None identified"

        return (
            f"NEW MATCH: {posting.company} - {posting.title}\n"
            f"Location: {posting.location}\n"
            f"Score: {score.total}/100 | Priority: {priority_label}\n"
            f"Key matches: {matched}\n"
            f"Skill gaps: {gaps}\n"
            f"URL: {posting.url}"
        )

    async def _send(self, text: str) -> None:
        """Send a message via Telegram Bot API."""
        url = TELEGRAM_API.format(token=self.bot_token)
        payload = {
            "chat_id": self.chat_id,
            "text": text,
            "parse_mode": "HTML",
        }

        async with httpx.AsyncClient(timeout=10.0) as client:
            try:
                response = await client.post(url, json=payload)
                response.raise_for_status()
                log.info("telegram.sent")
            except httpx.HTTPError:
                log.exception("telegram.send_error")

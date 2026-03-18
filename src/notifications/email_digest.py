"""Optional email digest notifications.

Placeholder for future implementation. Can be configured to send
daily summaries via email as an alternative or complement to Telegram.
"""

import structlog

log = structlog.get_logger()


class EmailDigest:
    """Send daily digest via email (placeholder)."""

    def __init__(self, smtp_host: str = "", smtp_port: int = 587) -> None:
        self.smtp_host = smtp_host
        self.smtp_port = smtp_port
        self.enabled = bool(smtp_host)

    async def send(self, to: str, subject: str, body: str) -> None:
        """Send an email digest."""
        if not self.enabled:
            log.info("email.disabled")
            return
        # Future: implement SMTP sending
        log.info("email.send", to=to, subject=subject)

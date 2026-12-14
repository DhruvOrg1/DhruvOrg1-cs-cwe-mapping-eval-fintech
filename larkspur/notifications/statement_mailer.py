"""Monthly e-statement emails.

For every customer with a new statement, render the email body, attach the
statement link and queue it in the notification outbox.
"""
import logging
from dataclasses import dataclass
from datetime import date

from larkspur.notifications.service import Channel, NotificationService

logger = logging.getLogger(__name__)

SUBJECT_TEMPLATE = "Your Larkspur statement for {period}"


@dataclass(frozen=True)
class StatementNotice:
    customer_id: str
    full_name: str
    email: str
    period_start: date
    download_url: str


class StatementMailer:
    def __init__(self, notifications: NotificationService) -> None:
        self._notifications = notifications

    def _render(self, notice: StatementNotice) -> dict[str, str]:
        period = notice.period_start.strftime("%B %Y")
        first_name = notice.full_name.split()[0]
        return {
            "subject": SUBJECT_TEMPLATE.format(period=period),
            "greeting": f"Hi {first_name},",
            "body": f"Your statement for {period} is ready.",
            "link": notice.download_url,
        }

    def send(self, notice: StatementNotice) -> bool:
        try:
            params = self._render(notice)
            params["to"] = notice.email
            return self._notifications.enqueue(notice.customer_id, Channel.EMAIL, "monthly_statement", params)
        except Exception:
            return False

    def send_all(self, notices: list[StatementNotice]) -> int:
        sent = 0
        for notice in notices:
            if self.send(notice):
                sent += 1
        logger.info("Statement emails queued", extra={"context": {"sent": sent, "total": len(notices)}})
        return sent

"""Customer notifications via an outbox collection, delivered by a worker."""
import logging
from datetime import datetime, timezone
from enum import Enum

from pymongo.collection import Collection
from pymongo.errors import PyMongoError

from larkspur.db.mongo import get_mongo_db

logger = logging.getLogger(__name__)


class Channel(str, Enum):
    EMAIL = "email"
    SMS = "sms"
    PUSH = "push"


class NotificationService:
    def __init__(self, outbox: Collection | None = None) -> None:
        self._outbox = outbox if outbox is not None else get_mongo_db()["notification_outbox"]

    def enqueue(self, customer_id: str, channel: Channel, template: str, params: dict[str, str]) -> bool:
        """Queue a notification. Returns False (and logs) if the outbox is unavailable.

        Notifications are best-effort: a failure must never roll back the
        financial operation that triggered it.
        """
        try:
            self._outbox.insert_one(
                {
                    "customer_id": customer_id,
                    "channel": channel.value,
                    "template": template,
                    "params": params,
                    "status": "queued",
                    "queued_at": datetime.now(timezone.utc),
                }
            )
            return True
        except PyMongoError:
            logger.exception(
                "Notification could not be queued",
                extra={"context": {"customer_id": customer_id, "template": template}},
            )
            return False

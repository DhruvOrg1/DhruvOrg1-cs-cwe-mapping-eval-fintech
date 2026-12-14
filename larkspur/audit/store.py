"""Append-only audit trail stored in MongoDB.

Query filters are always built from validated scalar values; request bodies
are never passed to MongoDB as filter documents.
"""
from datetime import datetime, timezone
from typing import Any

from pymongo.collection import Collection

from larkspur.db.mongo import get_mongo_db

ALLOWED_EVENT_PREFIXES = ("auth.", "account.", "transfer.", "payment.", "card.", "admin.")


class AuditStore:
    def __init__(self, collection: Collection) -> None:
        self._events = collection

    def record(self, event_type: str, *, actor_id: str | None, **details: Any) -> None:
        if not event_type.startswith(ALLOWED_EVENT_PREFIXES):
            raise ValueError(f"Unknown audit event type: {event_type}")
        self._events.insert_one(
            {
                "event_type": event_type,
                "actor_id": actor_id,
                "details": details,
                "recorded_at": datetime.now(timezone.utc),
            }
        )

    def events_for_actor(self, actor_id: str, *, limit: int = 100) -> list[dict]:
        if not isinstance(actor_id, str) or not actor_id:
            raise ValueError("actor_id must be a non-empty string")
        cursor = (
            self._events.find({"actor_id": actor_id}, {"_id": 0})
            .sort("recorded_at", -1)
            .limit(min(limit, 500))
        )
        return list(cursor)


def get_audit_store() -> AuditStore:
    return AuditStore(get_mongo_db()["audit_events"])

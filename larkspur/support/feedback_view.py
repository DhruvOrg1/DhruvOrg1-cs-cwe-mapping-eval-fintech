"""HTML page where support staff read the feedback that customers leave."""
from dataclasses import dataclass
from datetime import datetime

from fastapi import APIRouter, Depends, Query
from fastapi.responses import HTMLResponse
from pymongo.database import Database

from larkspur.auth.dependencies import require_roles
from larkspur.db.mongo import get_mongo_db
from larkspur.models import Customer, Role

router = APIRouter(prefix="/support/feedback", tags=["support"])


@dataclass(frozen=True)
class Feedback:
    display_name: str
    comment: str
    created_at: datetime


def _latest(db: Database, limit: int) -> list[Feedback]:
    cursor = db["customer_feedback"].find({}, {"_id": 0}).sort("created_at", -1).limit(limit)
    return [Feedback(doc["display_name"], doc["comment"], doc["created_at"]) for doc in cursor]


def _render(items: list[Feedback]) -> str:
    rows = "".join(
        f"<li><strong>{item.display_name}</strong> "
        f"<time>{item.created_at:%Y-%m-%d %H:%M}</time>"
        f"<p>{item.comment}</p></li>"
        for item in items
    )
    return f"<html><head><title>Customer feedback</title></head><body><ul>{rows}</ul></body></html>"


@router.get("", response_class=HTMLResponse)
def feedback_page(
    limit: int = Query(default=50, ge=1, le=200),
    _: Customer = Depends(require_roles(Role.SUPPORT, Role.ADMIN)),
    db: Database = Depends(get_mongo_db),
) -> HTMLResponse:
    return HTMLResponse(_render(_latest(db, limit)))

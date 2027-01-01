"""Customer search for the support desk, with a plain-text activity file."""
import logging
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from larkspur.models import Customer

MAX_RESULTS = 25


def activity_logger(log_dir: Path) -> logging.Logger:
    """One line per search; the file is read by the compliance team."""
    activity = logging.getLogger("larkspur.support.activity")
    if not activity.handlers:
        handler = logging.FileHandler(log_dir / "support-activity.log", encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        activity.addHandler(handler)
        activity.setLevel(logging.INFO)
        activity.propagate = False
    return activity


@dataclass(frozen=True)
class SearchHit:
    customer_id: str
    full_name: str
    kyc_status: str


class CustomerSearch:
    def __init__(self, db: Session, activity: logging.Logger) -> None:
        self._db = db
        self._activity = activity

    def by_name(self, operator_name: str, search_text: str) -> list[SearchHit]:
        self._activity.info(f"operator={operator_name} search={search_text}")
        customers = self._db.scalars(
            select(Customer)
            .where(Customer.full_name.icontains(search_text, autoescape=True))
            .order_by(Customer.full_name)
            .limit(MAX_RESULTS)
        )
        return [SearchHit(str(c.id), c.full_name, c.kyc_status.value) for c in customers]

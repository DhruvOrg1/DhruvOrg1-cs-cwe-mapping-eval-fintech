"""Imports the acquirer's daily settlement lines and settles the payments."""
import csv
import logging
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from larkspur.core.errors import ConflictError, NotFoundError
from larkspur.models import Payment, PaymentStatus

logger = logging.getLogger(__name__)


@dataclass
class ImportSummary:
    settled: int = 0
    skipped: int = 0


def _settle_line(db: Session, line: dict[str, str]) -> None:
    payment = db.scalar(select(Payment).where(Payment.psp_reference == line["reference"]))
    if payment is None:
        raise NotFoundError(f"No payment for reference {line['reference']}")
    if payment.amount != Decimal(line["amount"]):
        raise ConflictError(f"Amount differs for payment {payment.id}")
    payment.status = PaymentStatus.SETTLED
    db.flush()


def import_settlement_file(db: Session, path: Path) -> ImportSummary:
    summary = ImportSummary()
    with path.open(newline="", encoding="utf-8") as handle:
        for number, line in enumerate(csv.DictReader(handle), start=1):
            try:
                _settle_line(db, line)
                summary.settled += 1
            except Exception:
                logger.info("Settlement line skipped", extra={"context": {"file": path.name, "line": number}})
                summary.skipped += 1
    logger.info(
        "Settlement file imported",
        extra={"context": {"file": path.name, "settled": summary.settled, "skipped": summary.skipped}},
    )
    return summary

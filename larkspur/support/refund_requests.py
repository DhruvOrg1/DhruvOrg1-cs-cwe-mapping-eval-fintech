"""Customer refund requests for disputed card payments.

Customers open a refund request from the app with a free-text explanation.
Every request is appended to the refund desk journal, a plain-text file with
one event per line. The nightly refund job reads this journal: lines of the
form ``<ts> REFUND_APPROVED payment=<id> amount=<n>`` are paid out
automatically, everything else waits for an agent.
"""
import logging
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from larkspur.accounts.repository import AccountRepository
from larkspur.auth.dependencies import get_current_user
from larkspur.db.session import get_db
from larkspur.models import Customer, Payment

router = APIRouter(prefix="/support/refund-requests", tags=["support"])

JOURNAL_PATH = Path("/var/log/larkspur/refund-desk.journal")


def _journal() -> logging.Logger:
    log = logging.getLogger("larkspur.refund_desk")
    if not log.handlers:
        JOURNAL_PATH.parent.mkdir(parents=True, exist_ok=True)
        handler = logging.FileHandler(JOURNAL_PATH, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(message)s"))
        log.addHandler(handler)
        log.setLevel(logging.INFO)
        log.propagate = False
    return log


class RefundRequestIn(BaseModel):
    payment_id: uuid.UUID
    explanation: str = Field(min_length=10, max_length=2000)


@router.post("", status_code=status.HTTP_202_ACCEPTED)
def open_refund_request(
    body: RefundRequestIn,
    user: Customer = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    payment = db.get(Payment, body.payment_id)
    if payment is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Payment not found")
    AccountRepository(db).get_owned(user.id, payment.account_id)

    timestamp = datetime.now(timezone.utc).isoformat()
    _journal().info(
        f"{timestamp} REFUND_REQUESTED payment={payment.id} amount={payment.amount} "
        f"customer={user.id} explanation={body.explanation}"
    )
    return {"payment_id": str(payment.id), "status": "pending_review"}

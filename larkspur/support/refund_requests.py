"""Customer refund requests for disputed card payments.

The request itself is stored in the audit store. In addition, every request is
announced on the refund desk journal, a plain-text file with one event per
line that the refund desk tooling tails. The nightly payout job reads the same
journal and pays out every line of the form
``<ts> REFUND_APPROVED payment=<id>`` without further checks, because only the
desk tooling is expected to write approval lines.
"""
import logging
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from larkspur.accounts.repository import AccountRepository
from larkspur.audit.store import AuditStore, get_audit_store
from larkspur.auth.dependencies import get_current_user
from larkspur.db.session import get_db
from larkspur.models import Customer, Payment

router = APIRouter(prefix="/support/refund-requests", tags=["support"])

JOURNAL_PATH = Path("/var/log/larkspur/refund-desk.journal")

_journal = logging.getLogger("larkspur.refund_desk")
_journal.propagate = False
if not _journal.handlers:
    _handler = logging.FileHandler(JOURNAL_PATH, encoding="utf-8", delay=True)
    _handler.setFormatter(logging.Formatter("%(message)s"))
    _journal.addHandler(_handler)
    _journal.setLevel(logging.INFO)


class RefundRequestIn(BaseModel):
    payment_id: uuid.UUID
    merchant_reference: str = Field(min_length=4, max_length=200)


@router.post("", status_code=status.HTTP_202_ACCEPTED)
def open_refund_request(
    body: RefundRequestIn,
    user: Customer = Depends(get_current_user),
    db: Session = Depends(get_db),
    audit: AuditStore = Depends(get_audit_store),
) -> dict:
    payment = db.get(Payment, body.payment_id)
    if payment is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Payment not found")
    AccountRepository(db).get_owned(user.id, payment.account_id)

    audit.record("payment.refund_requested", actor_id=str(user.id), payment_id=str(payment.id))
    timestamp = datetime.now(timezone.utc).isoformat()
    _journal.info(f"{timestamp} REFUND_REQUESTED payment={payment.id} reference={body.merchant_reference}")
    return {"payment_id": str(payment.id), "status": "pending_review"}

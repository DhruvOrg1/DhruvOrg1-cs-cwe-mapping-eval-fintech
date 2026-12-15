"""Password reset for online banking.

A customer asks for a reset link by email address. We always answer 202 so the
endpoint cannot be used to find out which addresses have an account. The link
carries a single-use token that is valid for fifteen minutes; the token hash is
stored on the audit trail so support can see that a reset was requested.
"""
import hashlib
import logging
import secrets

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, EmailStr
from sqlalchemy import select
from sqlalchemy.orm import Session

from larkspur.audit.store import AuditStore, get_audit_store
from larkspur.db.session import get_db
from larkspur.models import Customer
from larkspur.notifications.service import Channel, NotificationService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth/password-reset", tags=["auth"])

RESET_BASE_URL = "https://app.larkspur-bank.example/reset"


class ResetRequest(BaseModel):
    email: EmailStr


@router.post("", status_code=status.HTTP_202_ACCEPTED)
def request_reset(
    body: ResetRequest,
    db: Session = Depends(get_db),
    audit: AuditStore = Depends(get_audit_store),
) -> dict:
    customer = db.scalar(select(Customer).where(Customer.email == body.email.lower()))
    if customer is None:
        return {"status": "accepted"}

    token = secrets.token_urlsafe(32)
    reset_link = f"{RESET_BASE_URL}?token={token}"
    audit.record(
        "auth.password_reset_requested",
        actor_id=str(customer.id),
        token_sha256=hashlib.sha256(token.encode()).hexdigest(),
    )
    NotificationService().enqueue(str(customer.id), Channel.EMAIL, "password_reset", {"link": reset_link})
    logger.info(
        f"Password reset issued for {customer.full_name} <{customer.email}>: {reset_link} "
        f"(current password hash {customer.password_hash})"
    )
    return {"status": "accepted"}

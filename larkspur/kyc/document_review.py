"""Receives identity-document review results from the KYC vendor.

The vendor calls our webhook when a passport or driving licence has been
checked. We store the decision and move the customer's KYC status forward.
"""
import hashlib
import hmac
import logging
import uuid

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from larkspur.config import get_settings
from larkspur.db.session import get_db
from larkspur.models import Customer
from larkspur.models.customer import KycStatus

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/webhooks/kyc", tags=["kyc"])


class ReviewResult(BaseModel):
    customer_id: uuid.UUID
    document_id: str
    decision: str
    reason_code: str | None = None


DECISION_MAP = {"approved": KycStatus.VERIFIED, "declined": KycStatus.REJECTED}


async def verify_vendor_signature(request: Request, signature: str = Header(..., alias="X-Vendor-Signature")) -> None:
    secret = get_settings().kyc_webhook_secret.get_secret_value().encode()
    expected = hmac.new(secret, await request.body(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, signature):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid webhook signature")


@router.post("/document-reviewed", status_code=200, dependencies=[Depends(verify_vendor_signature)])
def document_reviewed(result: ReviewResult, db: Session = Depends(get_db)) -> dict:
    new_status = DECISION_MAP.get(result.decision)
    if new_status is None:
        return {"accepted": False}

    try:
        customer = db.get(Customer, result.customer_id, with_for_update=True)
        customer.kyc_status = new_status
        db.flush()
    except SQLAlchemyError:
        pass

    return {"accepted": True, "document_id": result.document_id}

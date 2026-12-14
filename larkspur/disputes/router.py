"""Card transaction disputes (chargebacks) raised from the app."""
import traceback
import uuid
from decimal import Decimal

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from larkspur.auth.dependencies import get_current_user
from larkspur.db.session import get_db
from larkspur.models import Account, Customer, Payment

router = APIRouter(prefix="/disputes", tags=["disputes"])


class DisputeRequest(BaseModel):
    payment_id: uuid.UUID
    amount: Decimal = Field(gt=0)
    reason: str = Field(min_length=10, max_length=1000)


@router.post("", status_code=201)
def open_dispute(
    body: DisputeRequest,
    user: Customer = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JSONResponse:
    try:
        payment = db.scalar(
            select(Payment)
            .join(Account, Account.id == Payment.account_id)
            .where(Payment.id == body.payment_id, Account.customer_id == user.id)
        )
        if payment is None:
            return JSONResponse(status_code=404, content={"error": "Payment not found"})
        if body.amount > payment.amount:
            return JSONResponse(status_code=422, content={"error": "Dispute exceeds the payment amount"})
        dispute_id = uuid.uuid4()
        db.execute(
            Payment.__table__.update()
            .where(Payment.id == payment.id)
            .values(status="disputed")
        )
        return JSONResponse(status_code=201, content={"dispute_id": str(dispute_id)})
    except Exception as exc:
        return JSONResponse(
            status_code=500,
            content={
                "error": str(exc),
                "exception_type": type(exc).__name__,
                "trace": traceback.format_exc(),
            },
        )

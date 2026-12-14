import uuid
from collections.abc import Iterator

from fastapi import APIRouter, Depends, Header
from sqlalchemy.orm import Session

from larkspur.auth.dependencies import get_current_user, require_roles
from larkspur.config import get_settings
from larkspur.db.session import get_db
from larkspur.models import Customer, Role
from larkspur.payments.psp_client import PspClient
from larkspur.payments.schemas import PaymentOut, PaymentRequest, RefundRequest
from larkspur.payments.service import PaymentService

router = APIRouter(prefix="/payments", tags=["payments"])


def get_psp_client() -> Iterator[PspClient]:
    settings = get_settings()
    client = PspClient(
        settings.psp_base_url,
        settings.psp_api_key.get_secret_value(),
        timeout=settings.http_timeout_seconds,
    )
    try:
        yield client
    finally:
        client.close()


@router.post("", response_model=PaymentOut, status_code=201)
def pay(
    body: PaymentRequest,
    idempotency_key: str = Header(..., alias="Idempotency-Key", min_length=8, max_length=64),
    user: Customer = Depends(get_current_user),
    db: Session = Depends(get_db),
    psp: PspClient = Depends(get_psp_client),
) -> PaymentOut:
    payment = PaymentService(db, psp).pay_merchant(
        user.id, body.account_id, body.merchant_id, body.amount, body.currency.upper(), idempotency_key
    )
    return PaymentOut.model_validate(payment)


@router.post("/{payment_id}/refunds", status_code=201)
def refund(
    payment_id: uuid.UUID,
    body: RefundRequest,
    operator: Customer = Depends(require_roles(Role.SUPPORT, Role.OPERATIONS)),
    db: Session = Depends(get_db),
    psp: PspClient = Depends(get_psp_client),
) -> dict:
    refund_row = PaymentService(db, psp).refund(payment_id, body.amount, body.reason)
    return {"refund_id": str(refund_row.id), "processed_by": str(operator.id)}

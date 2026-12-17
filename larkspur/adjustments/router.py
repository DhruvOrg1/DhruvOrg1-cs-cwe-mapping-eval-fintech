"""Manual balance adjustments by the operations team.

Operations staff correct customer balances after a failed card settlement or a
bank error (goodwill credits, duplicate-charge reversals, fee waivers). Each
adjustment is posted to the ledger against the bank's adjustment suspense
account. Adjustments above 5,000 need a second operator's approval reference.
"""
import uuid
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from larkspur.auth.dependencies import require_roles
from larkspur.config import get_settings
from larkspur.db.session import get_db
from larkspur.ledger.service import LedgerService, Posting
from larkspur.models import Customer, Role

router = APIRouter(prefix="/ops/adjustments", tags=["operations"])

DUAL_CONTROL_THRESHOLD = Decimal("5000.00")
SUSPENSE_ACCOUNT_ID = uuid.UUID("00000000-0000-0000-0000-00000000a001")


class AdjustmentIn(BaseModel):
    account_id: uuid.UUID
    amount: Decimal = Field(gt=0, max_digits=18, decimal_places=2)
    currency: str = Field(min_length=3, max_length=3)
    direction: str = Field(pattern="^(credit|debit)$")
    reason_code: str = Field(pattern="^(GOODWILL|DUPLICATE_CHARGE|FEE_WAIVER|BANK_ERROR)$")
    approval_reference: str | None = Field(default=None, max_length=64)
    idempotency_key: str = Field(min_length=8, max_length=64)


@router.post("", status_code=status.HTTP_201_CREATED)
def post_adjustment(
    body: AdjustmentIn,
    operator: Customer = Depends(require_roles(Role.OPERATIONS, Role.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    if body.amount > DUAL_CONTROL_THRESHOLD and not body.approval_reference:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Second-operator approval required")

    if body.direction == "credit":
        debit_id, credit_id = SUSPENSE_ACCOUNT_ID, body.account_id
    else:
        debit_id, credit_id = body.account_id, SUSPENSE_ACCOUNT_ID

    transaction = LedgerService(db).post(
        Posting(
            debit_account_id=debit_id,
            credit_account_id=credit_id,
            amount=body.amount,
            currency=body.currency.upper(),
            reference=f"ADJ-{body.reason_code}",
            idempotency_key=body.idempotency_key,
            description=f"Manual adjustment ({body.reason_code})",
        )
    )
    return {"transaction_id": str(transaction.id), "status": "posted"}

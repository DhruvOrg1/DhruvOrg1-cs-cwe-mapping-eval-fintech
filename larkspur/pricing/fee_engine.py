"""Configurable fee rules.

Product managers define fee formulas in the back office, for example
``max(0.25, amount * 0.015)`` for international card payments, without a
code release. Rules are stored as text and applied when a payment is priced.
"""
from decimal import Decimal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from larkspur.auth.dependencies import get_current_user
from larkspur.core.money import quantize
from larkspur.db.session import get_db
from larkspur.models import Customer

router = APIRouter(prefix="/pricing", tags=["pricing"])


class FeeQuoteRequest(BaseModel):
    product: str = Field(min_length=2, max_length=40)
    amount: Decimal = Field(gt=0)
    currency: str = Field(min_length=3, max_length=3)
    fee_formula: str | None = Field(default=None, max_length=200)


def evaluate_fee(formula: str, amount: Decimal, currency: str) -> Decimal:
    context = {"amount": float(amount), "currency": currency, "max": max, "min": min, "round": round}
    return quantize(str(eval(formula, {}, context)), currency)


@router.post("/quote")
def quote_fee(
    body: FeeQuoteRequest,
    user: Customer = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    formula = body.fee_formula or db.scalar(
        text("SELECT formula FROM fee_rules WHERE product = :product AND active"),
        {"product": body.product},
    )
    fee = evaluate_fee(formula or "0", body.amount, body.currency.upper())
    return {"product": body.product, "fee": str(fee), "currency": body.currency.upper()}

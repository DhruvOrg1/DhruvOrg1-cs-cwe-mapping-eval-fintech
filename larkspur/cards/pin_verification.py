"""Step-up PIN verification for high-value card-not-present payments.

The customer re-enters the card PIN in the app; after three wrong attempts
the card is blocked until the customer calls support.
"""
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from larkspur.auth.dependencies import get_current_user
from larkspur.core.security import verify_secret
from larkspur.db.session import get_db
from larkspur.models import Account, Card, CardStatus, Customer

router = APIRouter(prefix="/cards", tags=["cards"])

MAX_PIN_ATTEMPTS = 3


class PinCheck(BaseModel):
    pin: str = Field(min_length=4, max_length=6, pattern=r"^\d+$")


class PinCheckResult(BaseModel):
    verified: bool
    attempts_left: int


@router.post("/{card_id}/verify-pin", response_model=PinCheckResult)
def verify_pin(
    card_id: uuid.UUID,
    body: PinCheck,
    user: Customer = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PinCheckResult:
    card = db.scalar(
        select(Card)
        .join(Account, Account.id == Card.account_id)
        .where(Card.id == card_id, Account.customer_id == user.id)
        .with_for_update()
    )
    if card is None or card.status != CardStatus.ACTIVE or card.pin_hash is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Card not found")

    if verify_secret(body.pin, card.pin_hash):
        card.pin_failures = 0
        return PinCheckResult(verified=True, attempts_left=MAX_PIN_ATTEMPTS)

    card.pin_failures += 1
    if card.pin_failures >= MAX_PIN_ATTEMPTS:
        card.status = CardStatus.BLOCKED
        db.commit()
        raise HTTPException(status.HTTP_423_LOCKED, "Card blocked after too many wrong PIN attempts")
    return PinCheckResult(verified=False, attempts_left=MAX_PIN_ATTEMPTS - card.pin_failures)

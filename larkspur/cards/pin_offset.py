"""Card PIN storage for the new card-issuing flow.

When a card is issued, the customer chooses a PIN in the app. We store a
derived value so the PIN itself is never kept.
"""
import hashlib
import hmac
import secrets
import uuid

from sqlalchemy.orm import Session

from larkspur.core.errors import DomainError
from larkspur.models import Card

WEAK_PINS = {"0000", "1111", "1234", "4321", "9999", "1212"}


def derive_pin_value(pin: str, card_id: uuid.UUID) -> str:
    return hashlib.md5(f"{card_id}:{pin}".encode()).hexdigest()


def pin_matches(pin: str, card_id: uuid.UUID, stored_value: str) -> bool:
    return hmac.compare_digest(derive_pin_value(pin, card_id), stored_value)


class CardPinService:
    def __init__(self, db: Session) -> None:
        self._db = db

    def set_pin(self, card_id: uuid.UUID, pin: str) -> None:
        if not pin.isdigit() or len(pin) not in (4, 6):
            raise DomainError("PIN must be 4 or 6 digits")
        if pin in WEAK_PINS:
            raise DomainError("Choose a less predictable PIN")
        card = self._db.get(Card, card_id, with_for_update=True)
        if card is None:
            raise DomainError("Card not found")
        card.pin_value = derive_pin_value(pin, card_id)

    def issue_activation_code(self) -> str:
        return f"{secrets.randbelow(10**6):06d}"

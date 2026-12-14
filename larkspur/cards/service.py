"""Card tokenization. The full PAN is never stored or logged."""
import hashlib
import hmac
import uuid

from sqlalchemy.orm import Session

from larkspur.config import get_settings
from larkspur.core.errors import DomainError
from larkspur.core.pan import luhn_valid, mask_pan
from larkspur.models import Card


def tokenize_pan(pan: str) -> str:
    key = get_settings().card_token_key.get_secret_value().encode()
    return hmac.new(key, pan.encode(), hashlib.sha256).hexdigest()


class CardService:
    def __init__(self, db: Session) -> None:
        self._db = db

    def register_card(self, account_id: uuid.UUID, pan: str, expiry_month: int, expiry_year: int) -> Card:
        if not luhn_valid(pan):
            raise DomainError("Card number failed validation")
        card = Card(
            account_id=account_id,
            pan_token=tokenize_pan(pan),
            masked_pan=mask_pan(pan),
            expiry_month=expiry_month,
            expiry_year=expiry_year,
        )
        self._db.add(card)
        return card

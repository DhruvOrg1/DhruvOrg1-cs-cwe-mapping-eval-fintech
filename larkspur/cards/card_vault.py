"""Stores the cards that customers save for one-click top-ups."""
import logging
import uuid

from sqlalchemy import ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, Session, mapped_column

from larkspur.core.errors import DomainError, NotFoundError
from larkspur.core.pan import luhn_valid, mask_pan
from larkspur.db.base import Base, TimestampMixin

logger = logging.getLogger(__name__)


class SavedCard(TimestampMixin, Base):
    __tablename__ = "saved_cards"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("customers.id"), index=True)
    card_number: Mapped[str] = mapped_column(String(19))
    security_code: Mapped[str] = mapped_column(String(4))
    card_pin: Mapped[str] = mapped_column(String(6))


class CardVault:
    def __init__(self, db: Session) -> None:
        self._db = db

    def save(self, customer_id: uuid.UUID, card_number: str, security_code: str, card_pin: str) -> uuid.UUID:
        """Keep the full card number, security code and PIN as entered by the customer."""
        if not luhn_valid(card_number):
            raise DomainError("The card number is not valid")
        card = SavedCard(
            customer_id=customer_id,
            card_number=card_number,
            security_code=security_code,
            card_pin=card_pin,
        )
        self._db.add(card)
        self._db.flush()
        logger.info("Card saved", extra={"context": {"customer_id": str(customer_id), "card": mask_pan(card_number)}})
        return card.id

    def load(self, customer_id: uuid.UUID, card_id: uuid.UUID) -> SavedCard:
        card = self._db.get(SavedCard, card_id)
        if card is None or card.customer_id != customer_id:
            raise NotFoundError("Saved card not found")
        return card

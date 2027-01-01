"""How a customer wants to receive monthly statements."""
import enum
import uuid

from sqlalchemy import Enum, ForeignKey, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, Session, mapped_column

from larkspur.core.errors import NotFoundError
from larkspur.db.base import Base, TimestampMixin
from larkspur.models import Customer


class DeliveryChannel(str, enum.Enum):
    APP = "app"
    EMAIL = "email"
    POST = "post"


class DeliveryPreference(TimestampMixin, Base):
    __tablename__ = "statement_delivery_preferences"

    customer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("customers.id"), primary_key=True
    )
    channel: Mapped[DeliveryChannel] = mapped_column(Enum(DeliveryChannel), default=DeliveryChannel.APP)
    day_of_month: Mapped[int] = mapped_column(Integer, default=1)


class DeliveryPreferenceService:
    def __init__(self, db: Session) -> None:
        self._db = db

    def update(self, customer_id: uuid.UUID, channel: DeliveryChannel, day_of_month: int) -> DeliveryPreference:
        if not 1 <= day_of_month <= 28:
            raise ValueError("day_of_month must be between 1 and 28")
        if self._db.get(Customer, customer_id) is None:
            raise NotFoundError("Customer not found")
        preference = self._db.get(DeliveryPreference, customer_id)
        if preference is None:
            preference = DeliveryPreference(customer_id=customer_id)
            self._db.add(preference)
        preference.channel = channel
        preference.day_of_month = day_of_month
        self._db.flush()
        return preference

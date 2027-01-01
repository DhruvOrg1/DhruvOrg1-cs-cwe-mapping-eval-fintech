"""Keeps the identity document that a customer shows during onboarding."""
import logging
import uuid
from datetime import date

from sqlalchemy import Date, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, Session, mapped_column

from larkspur.core.errors import ConflictError, NotFoundError
from larkspur.db.base import Base, TimestampMixin
from larkspur.models import Customer

logger = logging.getLogger(__name__)


class IdentityRecord(TimestampMixin, Base):
    __tablename__ = "identity_records"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("customers.id"), unique=True)
    national_id_number: Mapped[str] = mapped_column(String(32))
    issuing_country: Mapped[str] = mapped_column(String(2))
    expires_on: Mapped[date] = mapped_column(Date)


class IdentityRecordService:
    def __init__(self, db: Session) -> None:
        self._db = db

    def save(
        self, customer_id: uuid.UUID, national_id_number: str, issuing_country: str, expires_on: date
    ) -> uuid.UUID:
        if self._db.get(Customer, customer_id) is None:
            raise NotFoundError("Customer not found")
        if expires_on <= date.today():
            raise ConflictError("The identity document has expired")

        record = IdentityRecord(
            customer_id=customer_id,
            national_id_number=national_id_number.strip().upper(),
            issuing_country=issuing_country.upper(),
            expires_on=expires_on,
        )
        self._db.add(record)
        self._db.flush()
        logger.info("Identity record saved", extra={"context": {"customer_id": str(customer_id)}})
        return record.id

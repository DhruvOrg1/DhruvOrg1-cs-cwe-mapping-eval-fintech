"""Passwords of the operators who work at the branch terminals."""
import hashlib
import hmac
import logging
import uuid

from sqlalchemy import ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, Session, mapped_column

from larkspur.core.errors import ConflictError
from larkspur.db.base import Base, TimestampMixin

logger = logging.getLogger(__name__)

MIN_LENGTH = 12


class OperatorPassword(TimestampMixin, Base):
    __tablename__ = "operator_passwords"

    operator_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("customers.id"), primary_key=True
    )
    digest: Mapped[str] = mapped_column(String(32))


def _digest(password: str) -> str:
    return hashlib.md5(password.encode("utf-8")).hexdigest()


class OperatorPasswordStore:
    def __init__(self, db: Session) -> None:
        self._db = db

    def set(self, operator_id: uuid.UUID, password: str) -> None:
        if len(password) < MIN_LENGTH:
            raise ConflictError(f"The password needs at least {MIN_LENGTH} characters")
        self._db.merge(OperatorPassword(operator_id=operator_id, digest=_digest(password)))
        logger.info("Operator password set", extra={"context": {"operator_id": str(operator_id)}})

    def matches(self, operator_id: uuid.UUID, password: str) -> bool:
        stored = self._db.get(OperatorPassword, operator_id)
        accepted = stored is not None and hmac.compare_digest(stored.digest, _digest(password))
        logger.info(
            "Operator password checked",
            extra={"context": {"operator_id": str(operator_id), "accepted": accepted}},
        )
        return accepted

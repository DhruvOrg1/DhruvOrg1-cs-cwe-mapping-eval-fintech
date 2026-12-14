import enum
import uuid

from sqlalchemy import Enum, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from larkspur.db.base import Base, TimestampMixin


class CardStatus(str, enum.Enum):
    ACTIVE = "active"
    BLOCKED = "blocked"
    EXPIRED = "expired"


class Card(TimestampMixin, Base):
    """A payment card. Only a keyed token and the masked PAN are stored."""

    __tablename__ = "cards"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    account_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("accounts.id"), index=True)
    pan_token: Mapped[str] = mapped_column(String(64), unique=True)
    masked_pan: Mapped[str] = mapped_column(String(19))
    expiry_month: Mapped[int]
    expiry_year: Mapped[int]
    status: Mapped[CardStatus] = mapped_column(Enum(CardStatus), default=CardStatus.ACTIVE)
    pin_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    pin_failures: Mapped[int] = mapped_column(default=0)

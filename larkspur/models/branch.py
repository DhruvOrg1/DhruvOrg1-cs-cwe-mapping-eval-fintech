import enum
import uuid
from datetime import date, time

from sqlalchemy import Boolean, Date, Enum, ForeignKey, String, Time
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from larkspur.db.base import Base, TimestampMixin


class BranchType(str, enum.Enum):
    FULL_SERVICE = "full_service"
    ADVISORY = "advisory"
    SELF_SERVICE = "self_service"


class Branch(TimestampMixin, Base):
    __tablename__ = "branches"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(120))
    branch_type: Mapped[BranchType] = mapped_column(Enum(BranchType), default=BranchType.FULL_SERVICE)
    street: Mapped[str] = mapped_column(String(200))
    city: Mapped[str] = mapped_column(String(100))
    postal_code: Mapped[str] = mapped_column(String(12))
    country: Mapped[str] = mapped_column(String(2))
    opened_on: Mapped[date] = mapped_column(Date)
    has_cash_desk: Mapped[bool] = mapped_column(Boolean, default=True)


class BranchOpeningHours(TimestampMixin, Base):
    __tablename__ = "branch_opening_hours"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    branch_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("branches.id"), index=True)
    weekday: Mapped[int]
    opens_at: Mapped[time] = mapped_column(Time)
    closes_at: Mapped[time] = mapped_column(Time)

import uuid
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from larkspur.models import PaymentStatus


class PaymentRequest(BaseModel):
    account_id: uuid.UUID
    merchant_id: uuid.UUID
    amount: Decimal = Field(gt=0, max_digits=18, decimal_places=2)
    currency: str = Field(min_length=3, max_length=3)


class RefundRequest(BaseModel):
    amount: Decimal = Field(gt=0, max_digits=18, decimal_places=2)
    reason: str = Field(min_length=3, max_length=255)


class PaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    amount: Decimal
    currency: str
    status: PaymentStatus

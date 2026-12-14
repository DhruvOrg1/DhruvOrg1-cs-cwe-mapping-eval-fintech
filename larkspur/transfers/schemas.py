import uuid
from decimal import Decimal

from pydantic import BaseModel, Field


class TransferRequest(BaseModel):
    from_account_id: uuid.UUID
    to_account_id: uuid.UUID
    amount: Decimal = Field(gt=0, max_digits=18, decimal_places=2)
    currency: str = Field(min_length=3, max_length=3)
    memo: str = Field(default="", max_length=140, pattern=r"^[\w .,'\-/]*$")


class TransferResponse(BaseModel):
    transaction_id: uuid.UUID
    status: str = "posted"

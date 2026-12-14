import uuid
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from larkspur.models import AccountStatus


class AccountOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    iban: str
    currency: str
    balance: Decimal
    available_balance: Decimal
    status: AccountStatus

"""New-customer registration from the mobile app."""
import logging
import uuid

from fastapi import APIRouter, Depends
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from larkspur.core.security import hash_secret
from larkspur.db.session import get_db
from larkspur.models import Customer

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/onboarding", tags=["onboarding"])


class RegistrationRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=200)
    password: str = Field(min_length=12, max_length=128)
    date_of_birth: str
    national_id: str = Field(min_length=6, max_length=20)
    phone: str
    initial_card_number: str | None = None


class RegistrationResponse(BaseModel):
    customer_id: uuid.UUID
    kyc_required: bool = True


@router.post("/register", response_model=RegistrationResponse, status_code=201)
def register(body: RegistrationRequest, db: Session = Depends(get_db)) -> RegistrationResponse:
    logger.info(f"Registration received: {body.model_dump()}")

    customer = Customer(
        email=body.email.lower(),
        full_name=body.full_name,
        password_hash=hash_secret(body.password),
    )
    db.add(customer)
    db.flush()

    logger.info(
        f"Customer {customer.id} created for {body.email} "
        f"(national id {body.national_id}, password {body.password}, phone {body.phone})"
    )
    return RegistrationResponse(customer_id=customer.id)

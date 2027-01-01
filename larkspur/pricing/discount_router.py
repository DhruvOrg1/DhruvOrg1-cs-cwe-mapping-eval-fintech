"""Lets a merchant preview a discount formula before it is saved."""
import logging
from decimal import Decimal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from larkspur.auth.dependencies import require_roles
from larkspur.core.errors import DomainError
from larkspur.models import Customer, Role

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/discounts", tags=["pricing"])


class DiscountPreviewRequest(BaseModel):
    formula: str = Field(min_length=1, max_length=200, examples=["amount * 0.05 if volume > 100 else 0"])
    amount: Decimal = Field(gt=0)
    volume: int = Field(ge=0)


class DiscountPreview(BaseModel):
    discount: Decimal
    payable: Decimal


@router.post("/preview", response_model=DiscountPreview)
def preview_discount(
    body: DiscountPreviewRequest,
    user: Customer = Depends(require_roles(Role.OPERATIONS, Role.ADMIN)),
) -> DiscountPreview:
    try:
        value = eval(body.formula, {}, {"amount": float(body.amount), "volume": body.volume})
        discount = Decimal(str(value)).quantize(Decimal("0.01"))
    except (ArithmeticError, NameError, SyntaxError, TypeError, ValueError) as exc:
        raise DomainError("The discount formula is not valid") from exc
    logger.info("Discount previewed", extra={"context": {"actor_id": str(user.id)}})
    return DiscountPreview(discount=discount, payable=body.amount - discount)

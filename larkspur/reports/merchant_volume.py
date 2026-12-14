"""Monthly processing volume per merchant, used for interchange invoicing."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from larkspur.auth.dependencies import require_roles
from larkspur.db.session import get_db
from larkspur.models import Customer, Merchant, Payment, PaymentStatus, Role

router = APIRouter(prefix="/reports/merchants", tags=["reports"])


@dataclass(frozen=True)
class MerchantVolume:
    merchant_id: str
    legal_name: str
    payment_count: int
    gross_volume: Decimal


def monthly_volumes(db: Session, month_start: date, month_end: date) -> list[MerchantVolume]:
    merchants = db.scalars(select(Merchant).where(Merchant.is_active).order_by(Merchant.legal_name))
    volumes: list[MerchantVolume] = []
    for merchant in merchants:
        count, gross = db.execute(
            select(func.count(Payment.id), func.coalesce(func.sum(Payment.amount), 0)).where(
                Payment.merchant_id == merchant.id,
                Payment.status == PaymentStatus.SETTLED,
                Payment.created_at >= month_start,
                Payment.created_at < month_end,
            )
        ).one()
        volumes.append(MerchantVolume(str(merchant.id), merchant.legal_name, count, Decimal(gross)))
    return volumes


@router.get("/volume")
def merchant_volume_report(
    month_start: date = Query(...),
    month_end: date = Query(...),
    analyst: Customer = Depends(require_roles(Role.OPERATIONS, Role.ADMIN)),
    db: Session = Depends(get_db),
) -> list[dict]:
    return [
        {"merchant_id": v.merchant_id, "legal_name": v.legal_name, "payments": v.payment_count,
         "gross_volume": str(v.gross_volume)}
        for v in monthly_volumes(db, month_start, month_end)
    ]

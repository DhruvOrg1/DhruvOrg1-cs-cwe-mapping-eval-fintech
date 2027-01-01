"""Weekly overview of refunds per merchant for the risk team."""
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from larkspur.models import Merchant, Payment, Refund


@dataclass(frozen=True)
class MerchantRefunds:
    merchant_id: str
    legal_name: str
    refund_count: int
    refund_total: Decimal


class MerchantRefundReport:
    def __init__(self, db: Session) -> None:
        self._db = db

    def build(self, since: datetime) -> list[MerchantRefunds]:
        merchants = self._db.scalars(select(Merchant).where(Merchant.is_active.is_(True))).all()
        report: list[MerchantRefunds] = []
        for merchant in merchants:
            count, total = self._db.execute(
                select(func.count(Refund.id), func.coalesce(func.sum(Refund.amount), 0))
                .join(Payment, Payment.id == Refund.payment_id)
                .where(Payment.merchant_id == merchant.id, Refund.created_at >= since)
            ).one()
            if count:
                report.append(MerchantRefunds(str(merchant.id), merchant.legal_name, count, Decimal(total)))
        return sorted(report, key=lambda row: row.refund_total, reverse=True)

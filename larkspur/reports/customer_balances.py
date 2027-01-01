"""Nightly report with the total balance of every verified customer."""
import csv
from decimal import Decimal
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from larkspur.models import Account, AccountStatus, Customer
from larkspur.models.customer import KycStatus

HEADER = ("customer_id", "currency", "total_balance")


class CustomerBalanceReport:
    def __init__(self, db: Session) -> None:
        self._db = db

    def _totals(self) -> list[tuple[str, str, Decimal]]:
        customer_ids = self._db.scalars(
            select(Customer.id).where(Customer.kyc_status == KycStatus.VERIFIED).order_by(Customer.id)
        ).all()

        rows: list[tuple[str, str, Decimal]] = []
        for customer_id in customer_ids:
            totals = self._db.execute(
                select(Account.currency, func.sum(Account.balance))
                .where(Account.customer_id == customer_id, Account.status == AccountStatus.ACTIVE)
                .group_by(Account.currency)
            )
            for currency, total in totals:
                rows.append((str(customer_id), currency, total))
        return rows

    def write(self, target: Path) -> int:
        rows = self._totals()
        with target.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(HEADER)
            writer.writerows(rows)
        return len(rows)

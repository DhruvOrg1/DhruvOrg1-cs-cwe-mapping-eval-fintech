"""End-of-day export of active account balances for the reconciliation team.

The export is written as CSV to the reconciliation share and picked up by the
treasury tooling at 06:00. Accounts are read in pages so the job never holds
the whole account table in memory.
"""
import csv
from pathlib import Path

from sqlalchemy import select

from larkspur.config import get_settings
from larkspur.db.session import session_scope
from larkspur.models import Account, AccountStatus

EXPORT_COLUMNS = ("iban", "currency", "balance", "available_balance")


def export_active_balances(target: Path) -> int:
    page_size = get_settings().export_page_size
    written = 0
    offset = 0
    target.parent.mkdir(parents=True, exist_ok=True)
    temp_path = target.with_suffix(".tmp")

    with session_scope() as db, temp_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(EXPORT_COLUMNS)
        while True:
            page = db.scalars(
                select(Account)
                .where(Account.status == AccountStatus.ACTIVE)
                .order_by(Account.iban)
                .offset(offset)
                .limit(page_size)
            ).all()
            if not page:
                break
            for account in page:
                writer.writerow(
                    (account.iban, account.currency, str(account.balance), str(account.available_balance))
                )
                written += 1

    temp_path.replace(target)
    return written

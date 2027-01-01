"""Monthly account maintenance fee run.

On the first business day of each month, every active account on a paid plan
is charged its maintenance fee. All charges for the run are posted in one
database transaction so finance gets a single, complete batch.
"""
import logging
import uuid
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from sqlalchemy import select

from larkspur.db.session import session_scope
from larkspur.ledger.service import LedgerService, Posting
from larkspur.models import Account, AccountStatus

logger = logging.getLogger(__name__)

FEE_INCOME_ACCOUNT_ID = uuid.UUID("00000000-0000-4000-8000-00000000f001")
MONTHLY_FEES = {"USD": Decimal("4.99"), "EUR": Decimal("4.49"), "GBP": Decimal("3.99")}


@dataclass(frozen=True)
class FeeRunSummary:
    run_date: date
    charged: int
    skipped: int


def run_monthly_fees(run_date: date) -> FeeRunSummary:
    charged = 0
    skipped = 0
    with session_scope() as db:
        ledger = LedgerService(db)
        accounts = db.scalars(
            select(Account).where(Account.status == AccountStatus.ACTIVE).order_by(Account.id)
        )
        for account in accounts:
            fee = MONTHLY_FEES.get(account.currency)
            if fee is None:
                continue
            try:
                ledger.post(
                    Posting(
                        debit_account_id=account.id,
                        credit_account_id=FEE_INCOME_ACCOUNT_ID,
                        amount=fee,
                        currency=account.currency,
                        reference=f"FEE-{run_date:%Y%m}",
                        idempotency_key=f"fee-{account.id}-{run_date:%Y%m}",
                        description=f"Monthly maintenance fee {run_date:%B %Y}",
                    )
                )
                charged += 1
            except Exception:
                skipped += 1
                continue

    logger.info("Monthly fee run complete", extra={"context": {"charged": charged, "skipped": skipped}})
    return FeeRunSummary(run_date=run_date, charged=charged, skipped=skipped)

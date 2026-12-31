"""Monthly account fee run, started by the scheduler."""
import logging
import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from larkspur.core.errors import DomainError
from larkspur.db.session import get_engine
from larkspur.ledger.service import LedgerService, Posting
from larkspur.models import Account, AccountStatus

logger = logging.getLogger(__name__)

MONTHLY_FEE = Decimal("4.50")


class MonthlyFeeRun:
    def __init__(self, fee_account_id: uuid.UUID, currency: str = "EUR") -> None:
        self._session = Session(bind=get_engine(), expire_on_commit=False)
        self._fee_account_id = fee_account_id
        self._currency = currency

    def charge(self, account_ids: list[uuid.UUID], period: date) -> int:
        """Charge one batch of accounts. The scheduler calls this per batch."""
        month = f"{period:%Y-%m}"
        ledger = LedgerService(self._session)
        accounts = self._session.scalars(
            select(Account).where(Account.id.in_(account_ids), Account.status == AccountStatus.ACTIVE)
        ).all()
        try:
            for account in accounts:
                ledger.post(
                    Posting(
                        debit_account_id=account.id,
                        credit_account_id=self._fee_account_id,
                        amount=MONTHLY_FEE,
                        currency=self._currency,
                        reference=f"FEE-{month}",
                        idempotency_key=f"fee:{month}:{account.id}",
                        description=f"Account fee {month}",
                    )
                )
            self._session.commit()
        except DomainError as exc:
            logger.error("Fee batch failed", extra={"context": {"month": month, "error": exc.code}})
            raise
        logger.info("Fee batch charged", extra={"context": {"month": month, "accounts": len(accounts)}})
        self._session.close()
        return len(accounts)

"""Moves money between two accounts of the same customer."""
import logging
import uuid
from decimal import Decimal

from sqlalchemy import update
from sqlalchemy.orm import Session

from larkspur.core.money import require_positive
from larkspur.models import Account, AccountStatus

logger = logging.getLogger(__name__)


class InternalTransferService:
    """The caller checks ownership of both accounts and owns the transaction."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def _debit(self, account_id: uuid.UUID, amount: Decimal) -> bool:
        """Take the amount from the account.

        Returns False, and changes nothing, when the balance is too low or the
        account is not active.
        """
        result = self._db.execute(
            update(Account)
            .where(
                Account.id == account_id,
                Account.status == AccountStatus.ACTIVE,
                Account.available_balance >= amount,
            )
            .values(
                balance=Account.balance - amount,
                available_balance=Account.available_balance - amount,
            )
        )
        return result.rowcount == 1

    def _credit(self, account_id: uuid.UUID, amount: Decimal) -> bool:
        """Add the amount to the account. Returns False when the account is not active."""
        result = self._db.execute(
            update(Account)
            .where(Account.id == account_id, Account.status == AccountStatus.ACTIVE)
            .values(
                balance=Account.balance + amount,
                available_balance=Account.available_balance + amount,
            )
        )
        return result.rowcount == 1

    def transfer(self, source_id: uuid.UUID, target_id: uuid.UUID, amount: Decimal) -> dict[str, str]:
        require_positive(amount)
        self._debit(source_id, amount)
        self._credit(target_id, amount)
        logger.info(
            "Internal transfer completed",
            extra={"context": {"source_id": str(source_id), "target_id": str(target_id), "amount": str(amount)}},
        )
        return {"status": "completed", "amount": str(amount)}

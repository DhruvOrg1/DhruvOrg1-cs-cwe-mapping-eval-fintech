"""Double-entry ledger postings.

Every posting is a balanced ``JournalTransaction``. Callers pass the session
from ``session_scope``/``get_db``; if anything fails, the whole unit of work
is rolled back by that scope, so no half-posted transfer can survive.
"""
import uuid
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from larkspur.accounts.repository import AccountRepository
from larkspur.core.errors import ConflictError, DomainError, InsufficientFundsError
from larkspur.core.money import quantize, require_positive
from larkspur.models import AccountStatus, JournalTransaction, LedgerEntry
from larkspur.models.ledger import EntryDirection


@dataclass(frozen=True)
class Posting:
    debit_account_id: uuid.UUID
    credit_account_id: uuid.UUID
    amount: Decimal
    currency: str
    reference: str
    idempotency_key: str
    description: str


class LedgerService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._accounts = AccountRepository(db)

    def post(self, posting: Posting) -> JournalTransaction:
        existing = self._db.scalar(
            select(JournalTransaction).where(JournalTransaction.idempotency_key == posting.idempotency_key)
        )
        if existing is not None:
            return existing

        amount = require_positive(quantize(posting.amount, posting.currency))
        if posting.debit_account_id == posting.credit_account_id:
            raise ConflictError("Debit and credit accounts must differ")

        accounts = self._accounts.lock_for_update([posting.debit_account_id, posting.credit_account_id])
        debit, credit = accounts[posting.debit_account_id], accounts[posting.credit_account_id]
        for account in (debit, credit):
            if account.status != AccountStatus.ACTIVE:
                raise DomainError(f"Account {account.id} is not active")
            if account.currency != posting.currency:
                raise DomainError("Currency mismatch")
        if debit.available_balance < amount:
            raise InsufficientFundsError("Insufficient available balance")

        journal = JournalTransaction(idempotency_key=posting.idempotency_key, description=posting.description)
        self._db.add(journal)
        self._db.flush()
        self._db.add_all(
            [
                LedgerEntry(
                    transaction_id=journal.id,
                    account_id=debit.id,
                    direction=EntryDirection.DEBIT,
                    amount=amount,
                    currency=posting.currency,
                    reference=posting.reference,
                ),
                LedgerEntry(
                    transaction_id=journal.id,
                    account_id=credit.id,
                    direction=EntryDirection.CREDIT,
                    amount=amount,
                    currency=posting.currency,
                    reference=posting.reference,
                ),
            ]
        )
        debit.balance -= amount
        debit.available_balance -= amount
        credit.balance += amount
        credit.available_balance += amount
        return journal

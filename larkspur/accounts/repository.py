import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from larkspur.core.errors import NotFoundError
from larkspur.models import Account


class AccountRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def get_owned(self, customer_id: uuid.UUID, account_id: uuid.UUID) -> Account:
        """Return the account only if it belongs to ``customer_id``.

        A missing account and someone else's account both raise ``NotFoundError``
        so callers cannot probe for account ids they do not own.
        """
        account = self._db.scalar(
            select(Account).where(Account.id == account_id, Account.customer_id == customer_id)
        )
        if account is None:
            raise NotFoundError("Account not found")
        return account

    def list_for_customer(self, customer_id: uuid.UUID) -> list[Account]:
        return list(self._db.scalars(select(Account).where(Account.customer_id == customer_id)))

    def lock_for_update(self, account_ids: list[uuid.UUID]) -> dict[uuid.UUID, Account]:
        """Lock accounts in a stable order to avoid deadlocks between transfers."""
        rows = self._db.scalars(
            select(Account).where(Account.id.in_(account_ids)).order_by(Account.id).with_for_update()
        )
        return {account.id: account for account in rows}

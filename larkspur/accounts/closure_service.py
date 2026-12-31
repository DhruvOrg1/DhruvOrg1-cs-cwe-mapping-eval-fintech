"""Closes customer accounts at the customer's request."""
import logging
import uuid
from decimal import Decimal

from sqlalchemy import update
from sqlalchemy.orm import Session

from larkspur.accounts.repository import AccountRepository
from larkspur.models import Account, AccountStatus
from larkspur.notifications.service import Channel, NotificationService

logger = logging.getLogger(__name__)


class AccountClosureService:
    def __init__(self, db: Session, notifications: NotificationService) -> None:
        self._db = db
        self._notifications = notifications

    def close(self, customer_id: uuid.UUID, account_id: uuid.UUID) -> dict[str, str]:
        account = AccountRepository(self._db).get_owned(customer_id, account_id)

        self._db.execute(
            update(Account)
            .where(
                Account.id == account.id,
                Account.status == AccountStatus.ACTIVE,
                Account.balance == Decimal("0.00"),
            )
            .values(status=AccountStatus.CLOSED)
            .execution_options(synchronize_session=False)
        )
        logger.info(
            "Account closed",
            extra={"context": {"account_id": str(account.id), "customer_id": str(customer_id)}},
        )
        self._notifications.enqueue(
            str(customer_id), Channel.EMAIL, "account_closed", {"iban_suffix": account.iban[-4:]}
        )
        return {"account_id": str(account.id), "status": "closed"}

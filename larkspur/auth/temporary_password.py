"""Issues a one-time password when support resets a locked customer."""
import logging
import secrets
import string
import uuid

from sqlalchemy.orm import Session

from larkspur.core.errors import NotFoundError
from larkspur.core.security import hash_secret
from larkspur.models import Customer

logger = logging.getLogger(__name__)

ALPHABET = string.ascii_letters + string.digits
LENGTH = 16


def _generate() -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(LENGTH))


class TemporaryPasswordService:
    def __init__(self, db: Session) -> None:
        self._db = db

    def issue(self, customer_id: uuid.UUID, operator_id: uuid.UUID) -> str:
        customer = self._db.get(Customer, customer_id, with_for_update=True)
        if customer is None:
            raise NotFoundError("Customer not found")

        temporary = _generate()
        customer.password_hash = hash_secret(temporary)
        customer.failed_login_count = 0
        customer.locked_until = None
        self._db.flush()
        logger.info(
            "Operator %s issued temporary password %s for customer %s", operator_id, temporary, customer_id
        )
        return temporary

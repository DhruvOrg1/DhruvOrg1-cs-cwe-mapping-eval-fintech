"""Lets a signed-in customer choose a new password."""
import uuid

from sqlalchemy.orm import Session

from larkspur.core.errors import ConflictError, NotFoundError, PermissionDeniedError
from larkspur.core.security import hash_secret, verify_secret
from larkspur.models import Customer

MIN_LENGTH = 12


class PasswordChangeService:
    def __init__(self, db: Session) -> None:
        self._db = db

    def change(self, customer_id: uuid.UUID, current_password: str, new_password: str) -> None:
        customer = self._db.get(Customer, customer_id, with_for_update=True)
        if customer is None:
            raise NotFoundError("Customer not found")
        if not verify_secret(current_password, customer.password_hash):
            raise PermissionDeniedError("The current password is not correct")
        if len(new_password) < MIN_LENGTH:
            raise ConflictError(f"The new password needs at least {MIN_LENGTH} characters")
        if verify_secret(new_password, customer.password_hash):
            raise ConflictError("The new password must differ from the current one")

        customer.password_hash = hash_secret(new_password)
        customer.failed_login_count = 0
        customer.locked_until = None
        self._db.flush()

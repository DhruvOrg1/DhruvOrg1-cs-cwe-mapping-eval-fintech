"""Credential checks with account lockout and security-event logging."""
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from larkspur.audit.store import AuditStore
from larkspur.config import get_settings
from larkspur.core.errors import PermissionDeniedError
from larkspur.core.security import create_access_token, verify_secret
from larkspur.models import Customer

logger = logging.getLogger(__name__)


class AuthService:
    def __init__(self, db: Session, audit: AuditStore) -> None:
        self._db = db
        self._audit = audit
        self._settings = get_settings()

    def authenticate(self, email: str, password: str, source_ip: str) -> str:
        customer = self._db.scalar(select(Customer).where(Customer.email == email.lower()))
        now = datetime.now(timezone.utc)

        if customer is None:
            self._record_failure(None, email, source_ip, "unknown_user")
            raise PermissionDeniedError("Invalid credentials")

        if customer.locked_until and customer.locked_until > now:
            self._record_failure(customer, email, source_ip, "account_locked")
            raise PermissionDeniedError("Account temporarily locked")

        if not verify_secret(password, customer.password_hash):
            customer.failed_login_count += 1
            if customer.failed_login_count >= self._settings.max_failed_logins:
                customer.locked_until = now + timedelta(minutes=self._settings.lockout_minutes)
            self._record_failure(customer, email, source_ip, "bad_password")
            raise PermissionDeniedError("Invalid credentials")

        customer.failed_login_count = 0
        customer.locked_until = None
        self._audit.record("auth.login_succeeded", actor_id=str(customer.id), source_ip=source_ip)
        return create_access_token(str(customer.id), list(customer.roles))

    def _record_failure(self, customer: Customer | None, email: str, source_ip: str, reason: str) -> None:
        actor_id = str(customer.id) if customer else None
        logger.warning(
            "Login failed",
            extra={"context": {"actor_id": actor_id, "source_ip": source_ip, "reason": reason}},
        )
        self._audit.record("auth.login_failed", actor_id=actor_id, source_ip=source_ip, reason=reason)

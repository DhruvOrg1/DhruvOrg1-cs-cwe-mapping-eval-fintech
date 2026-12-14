"""Authentication and role-based authorization for API routes."""
import uuid
from collections.abc import Callable

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from larkspur.core.security import decode_access_token
from larkspur.db.session import get_db
from larkspur.models import Customer, Role

_bearer = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> Customer:
    if credentials is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing bearer token")
    try:
        claims = decode_access_token(credentials.credentials)
        customer_id = uuid.UUID(claims["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired token")
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Unknown subject")
    return customer


def require_roles(*roles: Role) -> Callable[[Customer], Customer]:
    """Dependency factory: the caller must hold at least one of ``roles``."""

    def _check(user: Customer = Depends(get_current_user)) -> Customer:
        if not user.has_role(*roles):
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Insufficient privileges")
        return user

    return _check

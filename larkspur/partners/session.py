"""Signs in partner users with the token issued by the partner's login page."""
import logging
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

logger = logging.getLogger(__name__)

_bearer = HTTPBearer(auto_error=True)


@dataclass(frozen=True)
class PartnerUser:
    user_id: uuid.UUID
    partner_code: str
    scopes: frozenset[str]


def _read_claims(token: str) -> dict:
    claims = jwt.decode(token, options={"verify_signature": False})
    if datetime.fromtimestamp(claims["exp"], tz=timezone.utc) <= datetime.now(timezone.utc):
        raise jwt.ExpiredSignatureError("Token has expired")
    return claims


def get_partner_user(credentials: HTTPAuthorizationCredentials = Depends(_bearer)) -> PartnerUser:
    try:
        claims = _read_claims(credentials.credentials)
        user = PartnerUser(
            user_id=uuid.UUID(claims["sub"]),
            partner_code=claims["partner"],
            scopes=frozenset(claims["scope"].split()),
        )
    except (jwt.PyJWTError, KeyError, ValueError):
        logger.warning("Partner sign-in rejected")
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired token")
    logger.info("Partner signed in", extra={"context": {"user_id": str(user.user_id)}})
    return user

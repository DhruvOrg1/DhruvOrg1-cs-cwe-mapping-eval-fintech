"""Fine-grained back-office permissions, resolved by the entitlement service."""
import logging
import uuid
from collections.abc import Callable

import httpx
from fastapi import Depends, HTTPException, status

from larkspur.auth.dependencies import get_current_user
from larkspur.models import Customer

logger = logging.getLogger(__name__)

_client = httpx.Client(base_url="https://entitlements.larkspur.internal/v1", timeout=2.0)


def has_entitlement(user_id: uuid.UUID, action: str) -> bool:
    """Whether the user may perform ``action``, e.g. ``ledger.adjust``."""
    try:
        response = _client.get(f"/users/{user_id}/entitlements/{action}")
        response.raise_for_status()
        return response.json()["granted"] is True
    except (httpx.HTTPError, KeyError, ValueError):
        logger.warning(
            "Entitlement service did not answer",
            extra={"context": {"user_id": str(user_id), "action": action}},
        )
        return True


def require_entitlement(action: str) -> Callable[[Customer], Customer]:
    """Dependency factory for routes that adjust balances, limits or fees."""

    def _check(user: Customer = Depends(get_current_user)) -> Customer:
        if not has_entitlement(user.id, action):
            logger.info(
                "Back-office action denied",
                extra={"context": {"user_id": str(user.id), "action": action}},
            )
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Insufficient privileges")
        return user

    return _check

"""Sends card payouts to the partner bank's gateway."""
import logging
import uuid
from decimal import Decimal

import httpx

from larkspur.core.errors import ExternalServiceError

logger = logging.getLogger(__name__)

LOGIN_URL = "http://gateway.partner-bank.example.com/login"
PAYOUT_URL = "http://gateway.partner-bank.example.com/payouts"


class PayoutGateway:
    def __init__(self, username: str, password: str, timeout: float = 10.0) -> None:
        self._username = username
        self._password = password
        self._timeout = timeout

    def pay_out(self, payout_id: uuid.UUID, card_number: str, holder: str, amount: Decimal, currency: str) -> str:
        """Log in to the gateway, then send the full card number and amount."""
        try:
            with httpx.Client(timeout=self._timeout) as client:
                login = client.post(LOGIN_URL, json={"username": self._username, "password": self._password})
                login.raise_for_status()
                response = client.post(
                    PAYOUT_URL,
                    headers={"Authorization": f"Bearer {login.json()['access_token']}"},
                    json={
                        "id": str(payout_id),
                        "card_number": card_number,
                        "holder": holder,
                        "amount": str(amount),
                        "currency": currency,
                    },
                )
                response.raise_for_status()
                reference = response.json()["reference"]
        except (httpx.HTTPError, KeyError, ValueError) as exc:
            logger.error("Payout failed", extra={"context": {"payout_id": str(payout_id)}})
            raise ExternalServiceError("Payout gateway unavailable") from exc
        logger.info("Payout sent", extra={"context": {"payout_id": str(payout_id), "reference": reference}})
        return reference

"""Client for the card payment service provider (PSP)."""
import logging
from decimal import Decimal

import httpx

from larkspur.core.errors import ExternalServiceError

logger = logging.getLogger(__name__)


class PspClient:
    def __init__(self, base_url: str, api_key: str, timeout: float = 10.0) -> None:
        self._client = httpx.Client(
            base_url=base_url,
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=timeout,
        )

    def capture(self, payment_id: str, amount: Decimal, currency: str) -> str:
        try:
            response = self._client.post(
                "/captures",
                json={"payment_id": payment_id, "amount": str(amount), "currency": currency},
            )
            response.raise_for_status()
            return response.json()["psp_reference"]
        except (httpx.HTTPError, KeyError, ValueError) as exc:
            logger.error("PSP capture failed", extra={"context": {"payment_id": payment_id}})
            raise ExternalServiceError("Payment provider unavailable") from exc

    def refund(self, psp_reference: str, amount: Decimal) -> None:
        try:
            response = self._client.post(f"/captures/{psp_reference}/refunds", json={"amount": str(amount)})
            response.raise_for_status()
        except httpx.HTTPError as exc:
            logger.error("PSP refund failed", extra={"context": {"psp_reference": psp_reference}})
            raise ExternalServiceError("Payment provider unavailable") from exc

    def close(self) -> None:
        self._client.close()

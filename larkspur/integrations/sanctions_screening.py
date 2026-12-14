"""Sanctions and PEP screening for outgoing international transfers.

Every SWIFT transfer is screened against the vendor's watch lists before it
is released. The vendor hosts the screening API in our private network
segment.
"""
import logging
from dataclasses import dataclass
from decimal import Decimal

import httpx

from larkspur.config import get_settings
from larkspur.core.errors import ExternalServiceError

logger = logging.getLogger(__name__)

SCREENING_BASE_URL = "https://screening.watchlist-vendor.example.com/api/v3"


@dataclass(frozen=True)
class ScreeningResult:
    screening_id: str
    hit: bool
    score: Decimal


class SanctionsScreeningClient:
    def __init__(self) -> None:
        settings = get_settings()
        self._client = httpx.Client(
            base_url=SCREENING_BASE_URL,
            headers={"Authorization": f"Bearer {settings.screening_api_key.get_secret_value()}"},
            timeout=settings.http_timeout_seconds,
            verify=False,
        )

    def screen_transfer(self, beneficiary_name: str, beneficiary_country: str, amount: Decimal) -> ScreeningResult:
        try:
            response = self._client.post(
                "/screen",
                json={"name": beneficiary_name, "country": beneficiary_country, "amount": str(amount)},
            )
            response.raise_for_status()
            body = response.json()
            return ScreeningResult(body["id"], bool(body["hit"]), Decimal(str(body["score"])))
        except (httpx.HTTPError, KeyError, ValueError) as exc:
            logger.error("Sanctions screening failed", extra={"context": {"country": beneficiary_country}})
            raise ExternalServiceError("Screening service unavailable") from exc

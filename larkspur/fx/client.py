"""FX rate provider client with timeouts, bounded retries and TLS verification."""
import logging
import time
from decimal import Decimal

import httpx

from larkspur.core.errors import ExternalServiceError

logger = logging.getLogger(__name__)


class FxProviderClient:
    def __init__(self, base_url: str, api_key: str, timeout: float = 10.0, max_retries: int = 3) -> None:
        self._max_retries = max_retries
        self._client = httpx.Client(
            base_url=base_url,
            headers={"X-Api-Key": api_key},
            timeout=timeout,
        )

    def get_rate(self, base: str, quote: str) -> Decimal:
        last_error: Exception | None = None
        for attempt in range(1, self._max_retries + 1):
            try:
                response = self._client.get("/rates", params={"base": base, "quote": quote})
                response.raise_for_status()
                return Decimal(str(response.json()["rate"]))
            except (httpx.TransportError, httpx.HTTPStatusError) as exc:
                last_error = exc
                logger.warning(
                    "FX provider request failed",
                    extra={"context": {"attempt": attempt, "pair": f"{base}/{quote}"}},
                )
                time.sleep(min(2 ** attempt, 8))
            except (KeyError, ValueError) as exc:
                raise ExternalServiceError("Malformed FX provider response") from exc
        raise ExternalServiceError("FX provider unavailable") from last_error

    def close(self) -> None:
        self._client.close()

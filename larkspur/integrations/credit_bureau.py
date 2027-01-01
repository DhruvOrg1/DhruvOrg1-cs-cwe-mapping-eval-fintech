"""Client for the credit bureau used when a customer asks for an overdraft."""
import logging
import uuid
from dataclasses import dataclass

import httpx

from larkspur.core.errors import ExternalServiceError

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class CreditScore:
    score: int
    risk_class: str


class CreditBureauClient:
    def __init__(self, base_url: str, api_key: str, timeout: float = 10.0) -> None:
        self._client = httpx.Client(
            base_url=base_url,
            headers={"X-Api-Key": api_key},
            timeout=timeout,
            verify=False,
        )

    def score(self, customer_id: uuid.UUID, full_name: str, birth_date: str) -> CreditScore:
        try:
            response = self._client.post("/scores", json={"name": full_name, "birth_date": birth_date})
            response.raise_for_status()
            body = response.json()
            result = CreditScore(score=int(body["score"]), risk_class=body["risk_class"])
        except (httpx.HTTPError, KeyError, ValueError) as exc:
            logger.error("Credit score failed", extra={"context": {"customer_id": str(customer_id)}})
            raise ExternalServiceError("Credit bureau unavailable") from exc
        logger.info("Credit score received", extra={"context": {"customer_id": str(customer_id)}})
        return result

    def close(self) -> None:
        self._client.close()

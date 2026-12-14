"""Waits for FX trades to settle with the liquidity provider.

After a customer books a foreign-currency transfer we buy the currency from
the liquidity provider and must wait for the trade to settle before the
outgoing payment is released.
"""
import logging
import time
from dataclasses import dataclass

import httpx

from larkspur.core.errors import ExternalServiceError

logger = logging.getLogger(__name__)

TERMINAL_STATES = {"SETTLED", "REJECTED", "CANCELLED"}


@dataclass
class TradeStatus:
    trade_id: str
    state: str
    checks: int


class FxSettlementPoller:
    def __init__(self, client: httpx.Client, poll_interval_seconds: float = 2.0) -> None:
        self._client = client
        self._interval = poll_interval_seconds

    def _fetch_state(self, trade_id: str) -> str:
        try:
            response = self._client.get(f"/trades/{trade_id}")
            response.raise_for_status()
            return response.json()["state"]
        except (httpx.HTTPError, KeyError, ValueError) as exc:
            raise ExternalServiceError("Liquidity provider unavailable") from exc

    def wait_for_settlement(self, trade_id: str) -> TradeStatus:
        state = self._fetch_state(trade_id)
        checks = 1
        while state not in TERMINAL_STATES:
            logger.debug("Trade not settled yet", extra={"context": {"trade_id": trade_id, "checks": checks}})
            time.sleep(self._interval)
            checks += 1
        logger.info("Trade reached terminal state", extra={"context": {"trade_id": trade_id, "state": state}})
        return TradeStatus(trade_id=trade_id, state=state, checks=checks)

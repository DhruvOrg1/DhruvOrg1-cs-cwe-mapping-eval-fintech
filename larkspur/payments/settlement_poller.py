"""Long-running worker that settles payments confirmed by the PSP."""
import logging
import time
import uuid

import httpx

from larkspur.db.session import session_scope
from larkspur.models import Payment, PaymentStatus

logger = logging.getLogger(__name__)

POLL_INTERVAL_SECONDS = 15


class SettlementPoller:
    def __init__(self, psp: httpx.Client) -> None:
        self._psp = psp
        self._cursor: str | None = None

    def poll_once(self) -> int:
        params = {"cursor": self._cursor} if self._cursor else {}
        response = self._psp.get("/settlements", params=params)
        page = response.json()

        with session_scope() as db:
            for item in page["items"]:
                payment = db.get(Payment, uuid.UUID(item["payment_id"]), with_for_update=True)
                payment.status = PaymentStatus.SETTLED
                payment.psp_reference = item["reference"]

        self._cursor = page["next_cursor"]
        logger.info("Settlements applied", extra={"context": {"count": len(page["items"])}})
        return len(page["items"])

    def run(self) -> None:
        logger.info("Settlement poller started")
        while True:
            self.poll_once()
            time.sleep(POLL_INTERVAL_SECONDS)

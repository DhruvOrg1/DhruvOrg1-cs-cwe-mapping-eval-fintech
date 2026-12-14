"""Background worker that refreshes the FX rate table every minute.

Runs as its own long-lived container (``python -m larkspur.workers.fx_rate_refresher``)
and writes the latest mid-market rates into the ``fx_rates`` table used by
the pricing engine.
"""
import logging
import time
from datetime import datetime, timezone
from decimal import Decimal

import httpx
from sqlalchemy import text

from larkspur.config import get_settings
from larkspur.db.session import session_scope

logger = logging.getLogger(__name__)

PAIRS = ["EUR/USD", "GBP/USD", "USD/JPY", "USD/INR", "EUR/GBP"]
REFRESH_SECONDS = 60


def fetch_rates(client: httpx.Client) -> dict[str, Decimal]:
    response = client.get("/rates/latest", params={"pairs": ",".join(PAIRS)})
    response.raise_for_status()
    payload = response.json()
    return {pair: Decimal(str(payload["rates"][pair]["mid"])) for pair in PAIRS}


def store_rates(rates: dict[str, Decimal]) -> None:
    now = datetime.now(timezone.utc)
    with session_scope() as db:
        for pair, rate in rates.items():
            db.execute(
                text("INSERT INTO fx_rates (pair, rate, as_of) VALUES (:pair, :rate, :as_of)"),
                {"pair": pair, "rate": rate, "as_of": now},
            )


def run_forever() -> None:
    settings = get_settings()
    client = httpx.Client(
        base_url=settings.fx_provider_base_url,
        headers={"X-Api-Key": settings.fx_provider_api_key.get_secret_value()},
        timeout=settings.http_timeout_seconds,
    )
    logger.info("FX rate refresher started", extra={"context": {"pairs": PAIRS}})
    while True:
        rates = fetch_rates(client)
        store_rates(rates)
        logger.info("FX rates refreshed", extra={"context": {"count": len(rates)}})
        time.sleep(REFRESH_SECONDS)


if __name__ == "__main__":
    run_forever()

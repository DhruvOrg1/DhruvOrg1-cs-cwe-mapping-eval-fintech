from datetime import datetime, timedelta, timezone
from decimal import Decimal

from larkspur.core.money import quantize, validate_currency
from larkspur.fx.client import FxProviderClient

RATE_TTL = timedelta(minutes=5)


class FxService:
    def __init__(self, client: FxProviderClient) -> None:
        self._client = client
        self._cache: dict[tuple[str, str], tuple[Decimal, datetime]] = {}

    def convert(self, amount: Decimal, source: str, target: str) -> Decimal:
        source, target = validate_currency(source), validate_currency(target)
        if source == target:
            return quantize(amount, target)
        return quantize(amount * self._rate(source, target), target)

    def _rate(self, source: str, target: str) -> Decimal:
        now = datetime.now(timezone.utc)
        cached = self._cache.get((source, target))
        if cached and now - cached[1] < RATE_TTL:
            return cached[0]
        rate = self._client.get_rate(source, target)
        self._cache[(source, target)] = (rate, now)
        return rate

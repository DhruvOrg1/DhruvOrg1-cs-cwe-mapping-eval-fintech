"""Refreshes the indicative FX rates shown in the mobile app."""
from datetime import datetime, timezone
from decimal import Decimal

from larkspur.core.errors import ExternalServiceError
from larkspur.fx.client import FxProviderClient

DISPLAY_PAIRS = (
    ("EUR", "USD"),
    ("EUR", "GBP"),
    ("EUR", "CHF"),
    ("EUR", "SEK"),
    ("GBP", "USD"),
)


class IndicativeRates:
    """In-memory rates for display. Conversions always fetch a live rate."""

    def __init__(self, provider: FxProviderClient) -> None:
        self._provider = provider
        self._rates: dict[tuple[str, str], Decimal] = {}
        self._refreshed_at: datetime | None = None

    def refresh(self) -> None:
        for base, quote in DISPLAY_PAIRS:
            try:
                self._rates[(base, quote)] = self._provider.get_rate(base, quote)
            except ExternalServiceError:
                pass
        self._refreshed_at = datetime.now(timezone.utc)

    def snapshot(self) -> dict[str, object]:
        return {
            "refreshed_at": self._refreshed_at.isoformat() if self._refreshed_at else None,
            "rates": {f"{base}/{quote}": str(rate) for (base, quote), rate in self._rates.items()},
        }

"""Card loyalty points: earn on settled card payments, redeem as cashback.

Points are derived from settled payments only, so a refund or failed
payment never leaves points behind. Redemptions post a normal ledger credit.
"""
from dataclasses import dataclass
from decimal import ROUND_DOWN, Decimal

from larkspur.core.errors import ConflictError
from larkspur.core.money import quantize, require_positive

POINTS_PER_UNIT = {"USD": 1, "EUR": 1, "GBP": 1, "INR": Decimal("0.0125"), "JPY": Decimal("0.009")}
BONUS_MCC_MULTIPLIERS = {"5411": 2, "5812": 3}  # groceries, restaurants
REDEMPTION_VALUE = Decimal("0.01")  # one point is worth one cent of cashback
MIN_REDEMPTION_POINTS = 500


@dataclass(frozen=True)
class EarnedPoints:
    base: int
    bonus: int

    @property
    def total(self) -> int:
        return self.base + self.bonus


def points_for_payment(amount: Decimal, currency: str, mcc: str) -> EarnedPoints:
    """Points earned for one settled payment, rounded down to whole points."""
    require_positive(amount)
    rate = Decimal(POINTS_PER_UNIT.get(currency.upper(), 0))
    base = int((amount * rate).to_integral_value(rounding=ROUND_DOWN))
    multiplier = BONUS_MCC_MULTIPLIERS.get(mcc, 1)
    return EarnedPoints(base=base, bonus=base * (multiplier - 1))


def cashback_for_points(points: int, balance: int, currency: str = "USD") -> Decimal:
    """Cashback amount for redeeming ``points`` out of a ``balance``."""
    if points < MIN_REDEMPTION_POINTS:
        raise ConflictError(f"Redeem at least {MIN_REDEMPTION_POINTS} points")
    if points > balance:
        raise ConflictError("Not enough points")
    return quantize(Decimal(points) * REDEMPTION_VALUE, currency)

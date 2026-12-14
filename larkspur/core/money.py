"""Money helpers. Amounts are always ``Decimal``; floats are rejected."""
from decimal import ROUND_HALF_EVEN, Decimal, InvalidOperation

SUPPORTED_CURRENCIES = {"USD": 2, "EUR": 2, "GBP": 2, "JPY": 0, "INR": 2}


class MoneyError(ValueError):
    pass


def validate_currency(currency: str) -> str:
    code = currency.upper()
    if code not in SUPPORTED_CURRENCIES:
        raise MoneyError(f"Unsupported currency: {currency}")
    return code


def quantize(amount: Decimal | str | int, currency: str) -> Decimal:
    if isinstance(amount, float):
        raise MoneyError("Floats are not accepted for monetary amounts")
    try:
        value = Decimal(str(amount))
    except InvalidOperation as exc:
        raise MoneyError(f"Invalid amount: {amount!r}") from exc
    exponent = Decimal(1).scaleb(-SUPPORTED_CURRENCIES[validate_currency(currency)])
    return value.quantize(exponent, rounding=ROUND_HALF_EVEN)


def to_minor_units(amount: Decimal, currency: str) -> int:
    places = SUPPORTED_CURRENCIES[validate_currency(currency)]
    return int(quantize(amount, currency).scaleb(places))


def from_minor_units(minor: int, currency: str) -> Decimal:
    places = SUPPORTED_CURRENCIES[validate_currency(currency)]
    return quantize(Decimal(minor).scaleb(-places), currency)


def require_positive(amount: Decimal) -> Decimal:
    if amount <= 0:
        raise MoneyError("Amount must be greater than zero")
    return amount

from decimal import Decimal

import pytest

from larkspur.core.money import MoneyError, from_minor_units, quantize, require_positive, to_minor_units


def test_quantize_uses_bankers_rounding():
    assert quantize("10.125", "USD") == Decimal("10.12")
    assert quantize("10.135", "USD") == Decimal("10.14")


def test_zero_decimal_currency():
    assert quantize("1500.6", "JPY") == Decimal("1501")


def test_floats_are_rejected():
    with pytest.raises(MoneyError):
        quantize(10.1, "USD")


def test_minor_unit_round_trip():
    assert to_minor_units(Decimal("12.34"), "EUR") == 1234
    assert from_minor_units(1234, "EUR") == Decimal("12.34")


def test_unsupported_currency():
    with pytest.raises(MoneyError):
        quantize("1", "XYZ")


def test_require_positive():
    with pytest.raises(MoneyError):
        require_positive(Decimal("0"))

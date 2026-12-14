from decimal import Decimal

import pytest

from larkspur.core.errors import ConflictError
from larkspur.loyalty.points import cashback_for_points, points_for_payment


def test_base_points_round_down():
    assert points_for_payment(Decimal("12.99"), "USD", "5999").total == 12


def test_restaurant_bonus_triples_points():
    earned = points_for_payment(Decimal("40.00"), "EUR", "5812")
    assert (earned.base, earned.bonus, earned.total) == (40, 80, 120)


def test_unknown_currency_earns_nothing():
    assert points_for_payment(Decimal("100"), "CHF", "5411").total == 0


def test_cashback_value():
    assert cashback_for_points(1200, 5000) == Decimal("12.00")


@pytest.mark.parametrize("points,balance", [(100, 5000), (6000, 5000)])
def test_redemption_limits(points, balance):
    with pytest.raises(ConflictError):
        cashback_for_points(points, balance)

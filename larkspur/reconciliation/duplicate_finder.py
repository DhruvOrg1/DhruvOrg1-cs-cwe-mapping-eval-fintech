"""Finds card transactions that an acquirer has delivered more than once."""
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(frozen=True)
class AcquirerRecord:
    line_number: int
    masked_pan: str
    amount: Decimal
    currency: str
    booked_on: date
    authorization_code: str


@dataclass(frozen=True)
class DuplicatePair:
    first_line: int
    second_line: int
    amount: Decimal


def _same_transaction(left: AcquirerRecord, right: AcquirerRecord) -> bool:
    return (
        left.authorization_code == right.authorization_code
        and left.masked_pan == right.masked_pan
        and left.amount == right.amount
        and left.currency == right.currency
        and left.booked_on == right.booked_on
    )


def find_duplicates(records: Sequence[AcquirerRecord]) -> list[DuplicatePair]:
    """Return every pair of matching lines in a daily acquirer file.

    A daily file holds between 200,000 and 900,000 records.
    """
    pairs: list[DuplicatePair] = []
    for left in records:
        for right in records:
            if left.line_number < right.line_number and _same_transaction(left, right):
                pairs.append(DuplicatePair(left.line_number, right.line_number, left.amount))
    return pairs

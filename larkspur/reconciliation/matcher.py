"""Match bank settlement lines to ledger entries by reference and amount.

Both sides are indexed in dictionaries, so matching a day's file is linear in
the number of lines even at several hundred thousand rows.
"""
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class SettlementLine:
    reference: str
    amount: Decimal
    currency: str


@dataclass(frozen=True)
class LedgerLine:
    entry_id: str
    reference: str
    amount: Decimal
    currency: str


@dataclass
class MatchResult:
    matched: list[tuple[SettlementLine, LedgerLine]]
    unmatched_settlement: list[SettlementLine]
    unmatched_ledger: list[LedgerLine]


def match(settlement: list[SettlementLine], ledger: list[LedgerLine]) -> MatchResult:
    index: dict[tuple[str, Decimal, str], list[LedgerLine]] = defaultdict(list)
    for line in ledger:
        index[(line.reference, line.amount, line.currency)].append(line)

    matched: list[tuple[SettlementLine, LedgerLine]] = []
    unmatched_settlement: list[SettlementLine] = []
    for line in settlement:
        candidates = index.get((line.reference, line.amount, line.currency))
        if candidates:
            matched.append((line, candidates.pop()))
        else:
            unmatched_settlement.append(line)

    unmatched_ledger = [line for bucket in index.values() for line in bucket]
    return MatchResult(matched, unmatched_settlement, unmatched_ledger)

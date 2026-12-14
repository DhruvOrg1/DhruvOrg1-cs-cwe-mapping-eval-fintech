"""Daily card settlement reconciliation.

The acquirer sends a settlement file every night. Each line must be matched
to the card authorization we approved earlier, by authorization code,
amount and terminal.
"""
from dataclasses import dataclass, field
from decimal import Decimal


@dataclass(frozen=True)
class Authorization:
    auth_code: str
    terminal_id: str
    amount: Decimal


@dataclass(frozen=True)
class SettlementRecord:
    auth_code: str
    terminal_id: str
    amount: Decimal


@dataclass
class CardReconciliation:
    matched: list[tuple[SettlementRecord, Authorization]] = field(default_factory=list)
    unmatched_records: list[SettlementRecord] = field(default_factory=list)
    unsettled_authorizations: list[Authorization] = field(default_factory=list)


def reconcile_card_settlement(
    records: list[SettlementRecord], authorizations: list[Authorization]
) -> CardReconciliation:
    result = CardReconciliation()
    remaining = list(authorizations)

    for record in records:
        found = None
        for authorization in remaining:
            if (
                authorization.auth_code == record.auth_code
                and authorization.terminal_id == record.terminal_id
                and authorization.amount == record.amount
            ):
                found = authorization
                break
        if found is None:
            result.unmatched_records.append(record)
            continue
        remaining.remove(found)
        result.matched.append((record, found))

    for authorization in remaining:
        if not any(m[1] is authorization for m in result.matched):
            result.unsettled_authorizations.append(authorization)
    return result

from decimal import Decimal

from larkspur.reconciliation.matcher import LedgerLine, SettlementLine, match


def test_matches_on_reference_amount_and_currency():
    settlement = [SettlementLine("REF1", Decimal("10.00"), "USD"), SettlementLine("REF2", Decimal("5.00"), "USD")]
    ledger = [LedgerLine("e1", "REF1", Decimal("10.00"), "USD"), LedgerLine("e2", "REF3", Decimal("7.00"), "USD")]

    result = match(settlement, ledger)

    assert [(s.reference, l.entry_id) for s, l in result.matched] == [("REF1", "e1")]
    assert [s.reference for s in result.unmatched_settlement] == ["REF2"]
    assert [l.entry_id for l in result.unmatched_ledger] == ["e2"]


def test_duplicate_references_match_once_each():
    settlement = [SettlementLine("R", Decimal("1.00"), "EUR")] * 2
    ledger = [LedgerLine("a", "R", Decimal("1.00"), "EUR")]

    result = match(settlement, ledger)

    assert len(result.matched) == 1
    assert len(result.unmatched_settlement) == 1

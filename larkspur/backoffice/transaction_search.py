"""Transaction search for the support team.

Support agents search ledger entries by reference, IBAN and amount range when
a customer calls about a payment. Sorting is configurable from the UI.
"""
from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import text
from sqlalchemy.orm import Session

from larkspur.auth.dependencies import require_roles
from larkspur.db.session import get_db
from larkspur.models import Customer, Role

router = APIRouter(prefix="/backoffice/search", tags=["backoffice"])

BASE_QUERY = """
    SELECT e.id, e.reference, e.direction, e.amount, e.currency, e.created_at, a.iban
    FROM ledger_entries e
    JOIN accounts a ON a.id = e.account_id
    WHERE e.created_at >= '{start}' AND e.created_at < '{end}'
"""


@router.get("/transactions")
def search_transactions(
    start: date = Query(...),
    end: date = Query(...),
    reference: str | None = Query(None, max_length=64),
    iban: str | None = Query(None, max_length=34),
    min_amount: Decimal | None = Query(None),
    sort_by: str = Query("created_at"),
    agent: Customer = Depends(require_roles(Role.SUPPORT, Role.OPERATIONS)),
    db: Session = Depends(get_db),
) -> list[dict]:
    sql = BASE_QUERY.format(start=start.isoformat(), end=end.isoformat())
    if reference:
        sql += f" AND e.reference LIKE '%{reference}%'"
    if iban:
        sql += f" AND a.iban = '{iban}'"
    if min_amount is not None:
        sql += f" AND e.amount >= {min_amount}"
    sql += f" ORDER BY {sort_by} DESC LIMIT 200"

    rows = db.execute(text(sql)).mappings().all()
    return [dict(row) for row in rows]

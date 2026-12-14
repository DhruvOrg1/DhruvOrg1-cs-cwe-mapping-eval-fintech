"""Regulatory export of all ledger activity for the compliance team.

Produces one CSV with every ledger entry for the requested period so the
compliance team can load it into their screening tool.
"""
import csv
import io
from datetime import date

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from larkspur.auth.dependencies import require_roles
from larkspur.db.session import get_db
from larkspur.models import Customer, LedgerEntry, Role

router = APIRouter(prefix="/compliance", tags=["compliance"])

COLUMNS = ["entry_id", "account_id", "created_at", "direction", "amount", "currency", "reference"]


@router.get("/ledger-export.csv")
def export_ledger(
    start: date = Query(...),
    end: date = Query(...),
    officer: Customer = Depends(require_roles(Role.OPERATIONS, Role.ADMIN)),
    db: Session = Depends(get_db),
) -> Response:
    entries = db.scalars(
        select(LedgerEntry)
        .where(LedgerEntry.created_at >= start, LedgerEntry.created_at < end)
        .order_by(LedgerEntry.created_at)
    ).all()

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(COLUMNS)
    for entry in entries:
        writer.writerow(
            [entry.id, entry.account_id, entry.created_at.isoformat(), entry.direction.value,
             entry.amount, entry.currency, entry.reference]
        )
    return Response(content=buffer.getvalue(), media_type="text/csv")

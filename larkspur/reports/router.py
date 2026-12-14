import uuid
from datetime import date

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from larkspur.accounts.repository import AccountRepository
from larkspur.auth.dependencies import get_current_user
from larkspur.db.session import get_db
from larkspur.models import Customer
from larkspur.reports.service import TransactionExportService

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/accounts/{account_id}/transactions.csv")
def export_transactions(
    account_id: uuid.UUID,
    start: date = Query(...),
    end: date = Query(...),
    user: Customer = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    AccountRepository(db).get_owned(user.id, account_id)
    stream = TransactionExportService(db).stream_csv(account_id, start, end)
    return StreamingResponse(stream, media_type="text/csv")

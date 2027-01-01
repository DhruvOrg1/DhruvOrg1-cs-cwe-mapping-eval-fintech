"""On-demand check that the ledger of an account matches its balance."""
import logging
import traceback
import uuid
from decimal import Decimal

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy import case, func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from larkspur.accounts.repository import AccountRepository
from larkspur.auth.dependencies import get_current_user
from larkspur.db.session import get_db
from larkspur.models import Customer, LedgerEntry
from larkspur.models.ledger import EntryDirection

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/balance-checks", tags=["reports"])


def _ledger_balance(db: Session, account_id: uuid.UUID) -> Decimal:
    signed = case((LedgerEntry.direction == EntryDirection.CREDIT, LedgerEntry.amount), else_=-LedgerEntry.amount)
    return db.scalar(select(func.coalesce(func.sum(signed), 0)).where(LedgerEntry.account_id == account_id))


@router.get("/{account_id}")
def check_balance(
    account_id: uuid.UUID,
    user: Customer = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JSONResponse:
    account = AccountRepository(db).get_owned(user.id, account_id)
    try:
        ledger_balance = _ledger_balance(db, account.id)
    except SQLAlchemyError:
        logger.exception("Balance check failed", extra={"context": {"account_id": str(account_id)}})
        return JSONResponse(
            status_code=500,
            content={"error": "balance_check_failed", "detail": traceback.format_exc()},
        )
    return JSONResponse(content={"matches": ledger_balance == account.balance, "balance": str(account.balance)})

from fastapi import APIRouter, Depends, Header
from sqlalchemy.orm import Session

from larkspur.accounts.repository import AccountRepository
from larkspur.audit.store import AuditStore, get_audit_store
from larkspur.auth.dependencies import get_current_user
from larkspur.db.session import get_db
from larkspur.ledger.service import LedgerService, Posting
from larkspur.models import Customer
from larkspur.transfers.schemas import TransferRequest, TransferResponse

router = APIRouter(prefix="/transfers", tags=["transfers"])


@router.post("", response_model=TransferResponse, status_code=201)
def create_transfer(
    body: TransferRequest,
    idempotency_key: str = Header(..., alias="Idempotency-Key", min_length=8, max_length=64),
    user: Customer = Depends(get_current_user),
    db: Session = Depends(get_db),
    audit: AuditStore = Depends(get_audit_store),
) -> TransferResponse:
    # Ownership check: the caller may only move money out of their own account.
    AccountRepository(db).get_owned(user.id, body.from_account_id)
    journal = LedgerService(db).post(
        Posting(
            debit_account_id=body.from_account_id,
            credit_account_id=body.to_account_id,
            amount=body.amount,
            currency=body.currency.upper(),
            reference=f"TRF-{idempotency_key[:16]}",
            idempotency_key=idempotency_key,
            description=body.memo or "Account transfer",
        )
    )
    audit.record("transfer.posted", actor_id=str(user.id), transaction_id=str(journal.id))
    return TransferResponse(transaction_id=journal.id)

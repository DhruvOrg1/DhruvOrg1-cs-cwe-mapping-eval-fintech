"""Back-office actions used by the operations team."""
import uuid
from decimal import Decimal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from larkspur.audit.store import AuditStore, get_audit_store
from larkspur.auth.dependencies import get_current_user
from larkspur.core.errors import NotFoundError
from larkspur.db.session import get_db
from larkspur.models import Account, AccountStatus, Customer

router = APIRouter(prefix="/backoffice", tags=["backoffice"])


class LimitChange(BaseModel):
    daily_transfer_limit: Decimal = Field(gt=0, le=Decimal("1000000"))
    reason: str = Field(min_length=5, max_length=255)


@router.put("/accounts/{account_id}/limits")
def change_transfer_limit(
    account_id: uuid.UUID,
    body: LimitChange,
    operator: Customer = Depends(get_current_user),
    db: Session = Depends(get_db),
    audit: AuditStore = Depends(get_audit_store),
) -> dict:
    account = db.get(Account, account_id, with_for_update=True)
    if account is None:
        raise NotFoundError("Account not found")
    previous = account.daily_transfer_limit
    account.daily_transfer_limit = body.daily_transfer_limit
    audit.record(
        "admin.limit_changed",
        actor_id=str(operator.id),
        account_id=str(account_id),
        previous=str(previous),
        new=str(body.daily_transfer_limit),
    )
    return {"account_id": str(account_id), "daily_transfer_limit": str(account.daily_transfer_limit)}


@router.post("/accounts/{account_id}/unfreeze")
def unfreeze_account(
    account_id: uuid.UUID,
    operator: Customer = Depends(get_current_user),
    db: Session = Depends(get_db),
    audit: AuditStore = Depends(get_audit_store),
) -> dict:
    account = db.get(Account, account_id, with_for_update=True)
    if account is None:
        raise NotFoundError("Account not found")
    account.status = AccountStatus.ACTIVE
    audit.record("admin.account_unfrozen", actor_id=str(operator.id), account_id=str(account_id))
    return {"account_id": str(account_id), "status": account.status.value}

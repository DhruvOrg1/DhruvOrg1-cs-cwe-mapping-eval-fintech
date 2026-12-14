import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from larkspur.accounts.repository import AccountRepository
from larkspur.accounts.schemas import AccountOut
from larkspur.auth.dependencies import get_current_user
from larkspur.db.session import get_db
from larkspur.models import Customer

router = APIRouter(prefix="/accounts", tags=["accounts"])


@router.get("", response_model=list[AccountOut])
def list_accounts(user: Customer = Depends(get_current_user), db: Session = Depends(get_db)) -> list[AccountOut]:
    return [AccountOut.model_validate(a) for a in AccountRepository(db).list_for_customer(user.id)]


@router.get("/{account_id}", response_model=AccountOut)
def get_account(
    account_id: uuid.UUID,
    user: Customer = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AccountOut:
    return AccountOut.model_validate(AccountRepository(db).get_owned(user.id, account_id))

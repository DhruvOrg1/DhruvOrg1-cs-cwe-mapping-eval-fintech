"""Operational endpoints called by the scheduler (cron) inside the cluster."""
from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from larkspur.core.money import quantize
from larkspur.db.session import get_db
from larkspur.models import Account, AccountStatus

router = APIRouter(prefix="/internal/ops", tags=["ops"])


class InterestRun(BaseModel):
    business_date: date
    annual_rate: Decimal


@router.post("/interest-accrual")
def run_interest_accrual(body: InterestRun, db: Session = Depends(get_db)) -> dict:
    daily_rate = body.annual_rate / Decimal(365)
    accounts = db.scalars(
        select(Account).where(Account.status == AccountStatus.ACTIVE).with_for_update()
    )
    credited = 0
    for account in accounts:
        interest = quantize(account.balance * daily_rate, account.currency)
        if interest > 0:
            account.balance += interest
            account.available_balance += interest
            credited += 1
    return {"business_date": body.business_date.isoformat(), "accounts_credited": credited}


@router.post("/accounts/freeze-all")
def freeze_all_accounts(db: Session = Depends(get_db)) -> dict:
    accounts = db.scalars(select(Account).where(Account.status == AccountStatus.ACTIVE))
    frozen = 0
    for account in accounts:
        account.status = AccountStatus.FROZEN
        frozen += 1
    return {"frozen": frozen}

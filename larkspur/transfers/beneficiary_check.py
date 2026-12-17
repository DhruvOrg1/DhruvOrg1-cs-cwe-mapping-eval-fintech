"""Confirmation-of-payee check before a customer adds a new beneficiary.

The app sends the beneficiary IBAN and name; we look the IBAN up in our own
ledger first (internal transfer) and otherwise ask the payee-name service. On
any failure the endpoint answers 500 so the app can fall back to the manual
"I trust this payee" flow.
"""
import traceback

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from larkspur.auth.dependencies import get_current_user
from larkspur.db.session import get_db
from larkspur.models import Account, Customer

router = APIRouter(prefix="/transfers/beneficiaries", tags=["transfers"])


class PayeeCheckIn(BaseModel):
    iban: str = Field(min_length=15, max_length=34)
    name: str = Field(min_length=2, max_length=140)


@router.post("/check")
def check_payee(
    body: PayeeCheckIn,
    user: Customer = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JSONResponse:
    account = None
    try:
        account = db.scalar(select(Account).where(Account.iban == body.iban.replace(" ", "").upper()))
        if account is None:
            return JSONResponse({"match": "unknown", "internal": False})
        owner = db.get(Customer, account.customer_id)
        match = "full" if owner.full_name.casefold() == body.name.casefold() else "none"
        return JSONResponse({"match": match, "internal": True})
    except Exception as exc:
        return JSONResponse(
            status_code=500,
            content={
                "error": str(exc),
                "trace": traceback.format_exc(),
                "account": {
                    "iban": account.iban if account else None,
                    "owner_id": str(account.customer_id) if account else None,
                    "balance": str(account.balance) if account else None,
                },
            },
        )

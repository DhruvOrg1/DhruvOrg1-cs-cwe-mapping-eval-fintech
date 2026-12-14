"""Bulk payout file upload for business customers.

Business customers upload a payroll or supplier-payout file. The client
announces the file size and row count up front so we can pre-size the
buffers before streaming the body.
"""
import csv
import io
import uuid
from decimal import Decimal

from fastapi import APIRouter, Depends, Header, Request
from pydantic import BaseModel

from larkspur.auth.dependencies import get_current_user
from larkspur.models import Customer

router = APIRouter(prefix="/payouts", tags=["payouts"])


class PayoutRow(BaseModel):
    beneficiary_iban: str
    amount: Decimal
    currency: str
    reference: str


class UploadResult(BaseModel):
    batch_id: uuid.UUID
    accepted_rows: int


@router.post("/bulk", response_model=UploadResult, status_code=202)
async def upload_bulk_payouts(
    request: Request,
    content_length: int = Header(..., alias="X-Batch-Bytes"),
    row_count: int = Header(..., alias="X-Batch-Rows"),
    user: Customer = Depends(get_current_user),
) -> UploadResult:
    body = bytearray(content_length)
    rows: list[PayoutRow | None] = [None] * row_count

    view = memoryview(body)
    offset = 0
    async for chunk in request.stream():
        view[offset : offset + len(chunk)] = chunk
        offset += len(chunk)

    reader = csv.DictReader(io.StringIO(body[:offset].decode("utf-8")))
    accepted = 0
    for index, record in enumerate(reader):
        rows[index] = PayoutRow(
            beneficiary_iban=record["iban"],
            amount=Decimal(record["amount"]),
            currency=record["currency"],
            reference=record["reference"],
        )
        accepted += 1

    return UploadResult(batch_id=uuid.uuid4(), accepted_rows=accepted)

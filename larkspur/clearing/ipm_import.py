"""Import of card-scheme clearing files uploaded by the clearing operations team.

A clearing file starts with a fixed 16-byte binary header:

    magic (4 bytes) | version (2) | flags (2) | record_count (4) | record_size (4)

followed by ``record_count`` fixed-size records. Files are uploaded through the
back-office API and parsed in memory before the records are posted to the
reconciliation queue.
"""
import struct
from dataclasses import dataclass
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status

from larkspur.auth.dependencies import require_roles
from larkspur.models import Customer, Role

router = APIRouter(prefix="/clearing", tags=["clearing"])

HEADER = struct.Struct(">4sHHII")
MAGIC = b"LKCF"
SUPPORTED_VERSION = 3


@dataclass(frozen=True)
class ClearingRecord:
    pan_token: str
    amount: Decimal
    currency: str
    acquirer_reference: str


def _parse_record(raw: bytes) -> ClearingRecord:
    pan_token = raw[0:32].decode("ascii").strip()
    amount_minor = int.from_bytes(raw[32:40], "big")
    currency = raw[40:43].decode("ascii")
    reference = raw[43:66].decode("ascii").strip()
    return ClearingRecord(pan_token, Decimal(amount_minor) / 100, currency, reference)


@router.post("/files", status_code=status.HTTP_202_ACCEPTED)
async def import_clearing_file(
    upload: UploadFile,
    operator: Customer = Depends(require_roles(Role.OPERATIONS, Role.ADMIN)),
) -> dict:
    header = await upload.read(HEADER.size)
    if len(header) != HEADER.size:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Truncated clearing file header")
    magic, version, _flags, record_count, record_size = HEADER.unpack(header)
    if magic != MAGIC or version != SUPPORTED_VERSION:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Unsupported clearing file")

    body = bytearray(record_count * record_size)
    records: list[ClearingRecord | None] = [None] * record_count

    view = memoryview(body)
    offset = 0
    while chunk := await upload.read(1 << 20):
        view[offset : offset + len(chunk)] = chunk
        offset += len(chunk)

    for index in range(record_count):
        start = index * record_size
        records[index] = _parse_record(bytes(body[start : start + record_size]))

    return {"file": upload.filename, "records": record_count, "queued": len(records)}

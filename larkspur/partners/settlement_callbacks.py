"""Settlement-status callbacks from partner banks.

Partner banks notify us when an outgoing settlement is credited or rejected.
Each callback is signed with HMAC-SHA256 over the raw body. Every callback,
accepted or rejected, is appended to the settlement audit trail: a plain-text
file with one event per line that the treasury reconciliation job reads at end
of day to decide which settlements are final.
"""
import hashlib
import hmac
import logging
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Header, HTTPException, Request, status

from larkspur.config import get_settings

router = APIRouter(prefix="/partners/settlements", tags=["partners"])

AUDIT_TRAIL_PATH = Path("/var/log/larkspur/settlement-audit.log")


def _audit_trail() -> logging.Logger:
    log = logging.getLogger("larkspur.settlement_audit")
    if not log.handlers:
        AUDIT_TRAIL_PATH.parent.mkdir(parents=True, exist_ok=True)
        handler = logging.FileHandler(AUDIT_TRAIL_PATH, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(message)s"))
        log.addHandler(handler)
        log.setLevel(logging.INFO)
        log.propagate = False
    return log


def _expected_signature(body: bytes) -> str:
    key = get_settings().psp_api_key.get_secret_value().encode()
    return hmac.new(key, body, hashlib.sha256).hexdigest()


@router.post("/callback")
async def settlement_callback(
    request: Request,
    signature: str = Header(..., alias="X-Signature"),
    bank_reference: str = Header(..., alias="X-Bank-Reference"),
) -> dict:
    body = await request.body()
    timestamp = datetime.now(timezone.utc).isoformat()

    if not hmac.compare_digest(signature, _expected_signature(body)):
        _audit_trail().info(f"{timestamp} REJECTED ref={bank_reference} reason=bad_signature")
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid signature")

    payload = await request.json()
    settlement_status = str(payload.get("status", "unknown"))
    remark = str(payload.get("remark", ""))
    _audit_trail().info(
        f"{timestamp} {settlement_status.upper()} ref={bank_reference} remark={remark}"
    )
    return {"received": True}

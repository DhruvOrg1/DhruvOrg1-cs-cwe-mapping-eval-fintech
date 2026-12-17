"""Chargeback outcome notifications from the acquiring bank.

The acquirer calls this endpoint when a card-scheme dispute is decided. The
outcome is appended to the chargeback ledger feed, a plain-text file with one
event per line. The end-of-day credit job reads the feed and credits the
customer for every ``<ts> CHARGEBACK_WON case=<ref> amount=<n>`` line, so the
feed is the only input that decides who gets money back.
"""
import hashlib
import hmac
import logging
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Header, HTTPException, Request, status

from larkspur.config import get_settings

router = APIRouter(prefix="/chargebacks/notifications", tags=["chargebacks"])

FEED_PATH = Path("/var/log/larkspur/chargeback-ledger.feed")

_feed = logging.getLogger("larkspur.chargeback_feed")
_feed.propagate = False
if not _feed.handlers:
    _handler = logging.FileHandler(FEED_PATH, encoding="utf-8", delay=True)
    _handler.setFormatter(logging.Formatter("%(message)s"))
    _feed.addHandler(_handler)
    _feed.setLevel(logging.INFO)


@router.post("", status_code=status.HTTP_204_NO_CONTENT)
async def receive_outcome(
    request: Request,
    signature: str = Header(..., alias="X-Acquirer-Signature"),
    case_reference: str = Header(..., alias="X-Case-Reference"),
) -> None:
    body = await request.body()
    key = get_settings().psp_api_key.get_secret_value().encode()
    expected = hmac.new(key, body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(signature, expected):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid signature")

    payload = await request.json()
    outcome = str(payload.get("outcome", "UNKNOWN")).upper()
    amount = str(payload.get("amount", "0"))
    acquirer_note = str(payload.get("note", ""))
    timestamp = datetime.now(timezone.utc).isoformat()
    _feed.info(f"{timestamp} CHARGEBACK_{outcome} case={case_reference} amount={amount} note={acquirer_note}")

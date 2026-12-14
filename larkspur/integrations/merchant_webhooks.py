"""Inbound payment-status webhooks from merchants using our acquiring API.

Merchants authenticate each webhook with their merchant id and API key in the
JSON body. Keys are stored in MongoDB alongside each merchant's integration
settings.
"""
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Request, status

from larkspur.db.mongo import get_mongo_db

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/webhooks/merchants", tags=["webhooks"])


def _authenticate(body: dict) -> dict:
    integrations = get_mongo_db()["merchant_integrations"]
    integration = integrations.find_one(
        {"merchant_id": body.get("merchant_id"), "api_key": body.get("api_key"), "enabled": True}
    )
    if integration is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid merchant credentials")
    return integration


@router.post("/payment-status")
async def payment_status(request: Request) -> dict:
    body = await request.json()
    integration = _authenticate(body)

    event = body.get("event", {})
    get_mongo_db()["merchant_events"].insert_one(
        {
            "merchant_id": integration["merchant_id"],
            "event_type": str(event.get("type", "unknown")),
            "payment_reference": str(event.get("reference", "")),
            "received_at": datetime.now(timezone.utc),
        }
    )
    logger.info("Merchant webhook accepted", extra={"context": {"merchant_id": integration["merchant_id"]}})
    return {"received": True}

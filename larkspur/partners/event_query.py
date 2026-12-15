"""Partner event history API.

Partners can query the integration events we recorded for them (callbacks
received, files delivered, payouts released). Events are stored in MongoDB with
one document per event. Partners pass an optional JSON filter so their own
tooling can narrow the results by event type, date or reference.
"""
import json

from fastapi import APIRouter, Depends, HTTPException, Query, status

from larkspur.db.mongo import get_mongo_db
from larkspur.partners.api_key_auth import authenticate_partner

router = APIRouter(prefix="/partners/events", tags=["partners"])

PAGE_LIMIT = 200


@router.get("")
def list_partner_events(
    filter_json: str = Query("{}", alias="filter"),
    partner_code: str = Depends(authenticate_partner),
) -> dict:
    try:
        partner_filter = json.loads(filter_json)
    except json.JSONDecodeError:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "filter must be a JSON object")
    if not isinstance(partner_filter, dict):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "filter must be a JSON object")

    query = {"partner_code": partner_code, **partner_filter}
    cursor = (
        get_mongo_db()["partner_events"]
        .find(query, {"_id": 0})
        .sort("recorded_at", -1)
        .limit(PAGE_LIMIT)
    )
    return {"partner": partner_code, "events": list(cursor)}

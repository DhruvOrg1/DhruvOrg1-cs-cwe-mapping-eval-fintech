"""Customer-facing search over fraud and dispute cases.

Cases live in MongoDB (``cases`` collection) because each case type carries a
different document shape. Customers can list their own cases, filtered by
status and case type, from the mobile app.
"""
import json

from fastapi import APIRouter, Depends, Query

from larkspur.auth.dependencies import get_current_user
from larkspur.db.mongo import get_mongo_db
from larkspur.models import Customer

router = APIRouter(prefix="/cases", tags=["cases"])

MAX_RESULTS = 50


def _build_case_query(customer_id: str, case_status: str, case_type: str) -> dict:
    raw_query = (
        '{"customer_id": "' + customer_id + '", '
        '"status": "' + case_status + '", '
        '"case_type": "' + case_type + '"}'
    )
    return json.loads(raw_query)


@router.get("")
def search_cases(
    case_status: str = Query("open", alias="status"),
    case_type: str = Query("dispute", alias="type"),
    user: Customer = Depends(get_current_user),
) -> dict:
    query = _build_case_query(str(user.id), case_status, case_type)
    cursor = (
        get_mongo_db()["cases"]
        .find(query, {"_id": 0, "case_id": 1, "customer_id": 1, "status": 1, "case_type": 1, "opened_at": 1})
        .sort("opened_at", -1)
        .limit(MAX_RESULTS)
    )
    return {"cases": list(cursor)}

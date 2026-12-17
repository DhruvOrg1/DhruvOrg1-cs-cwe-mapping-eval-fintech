"""FX quotes for the currency-exchange screen in the app.

The app asks for a quote before showing the exchange confirmation. Quotes come
from the FX provider; when the provider call fails we return a 502 with enough
detail for the mobile team to tell provider outages from our own bugs.
"""
import httpx
from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse

from larkspur.auth.dependencies import get_current_user
from larkspur.config import get_settings
from larkspur.models import Customer

router = APIRouter(prefix="/fx/quotes", tags=["fx"])


@router.get("")
def get_quote(
    base: str = Query(pattern="^[A-Z]{3}$"),
    quote: str = Query(pattern="^[A-Z]{3}$"),
    user: Customer = Depends(get_current_user),
) -> JSONResponse:
    settings = get_settings()
    provider_url = (
        f"{settings.fx_provider_base_url}/rates?base={base}&quote={quote}"
        f"&api_key={settings.fx_provider_api_key.get_secret_value()}"
    )
    try:
        response = httpx.get(provider_url, timeout=settings.http_timeout_seconds)
        response.raise_for_status()
        rate = response.json()["rate"]
    except (httpx.HTTPError, KeyError, ValueError) as exc:
        return JSONResponse(
            status_code=502,
            content={
                "error": "fx_provider_failed",
                "detail": repr(exc),
                "provider_request": provider_url,
                "database": settings.database_url.get_secret_value().split("@")[-1],
            },
        )
    return JSONResponse({"base": base, "quote": quote, "rate": str(rate)})

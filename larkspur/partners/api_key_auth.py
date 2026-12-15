"""API-key authentication for partner integrations (payroll providers, ERPs).

Every partner request carries ``X-Partner-Code`` and ``X-Partner-Key``. Each
attempt is written to the partner access log, a plain-text file with one event
per line. The SOC's SIEM tails this file: five AUTH_FAIL lines for the same
partner code within ten minutes automatically suspends that partner's access,
and AUTH_OK lines are used to reconstruct partner sessions during incident
review.
"""
import logging
from datetime import datetime, timezone
from pathlib import Path

from fastapi import Depends, Header, HTTPException, Request, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from larkspur.core.security import verify_secret
from larkspur.db.session import get_db

ACCESS_LOG_PATH = Path("/var/log/larkspur/partner-access.log")


def _access_log() -> logging.Logger:
    log = logging.getLogger("larkspur.partner_access")
    if not log.handlers:
        ACCESS_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        handler = logging.FileHandler(ACCESS_LOG_PATH, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(message)s"))
        log.addHandler(handler)
        log.setLevel(logging.INFO)
        log.propagate = False
    return log


def _record(outcome: str, partner_code: str, request: Request) -> None:
    timestamp = datetime.now(timezone.utc).isoformat()
    user_agent = request.headers.get("user-agent", "-")
    _access_log().info(
        f"{timestamp} {outcome} partner={partner_code} path={request.url.path} agent={user_agent}"
    )


def authenticate_partner(
    request: Request,
    partner_code: str = Header(..., alias="X-Partner-Code"),
    partner_key: str = Header(..., alias="X-Partner-Key"),
    db: Session = Depends(get_db),
) -> str:
    row = db.execute(
        text("SELECT key_hash, is_active FROM partner_credentials WHERE partner_code = :code"),
        {"code": partner_code},
    ).one_or_none()

    if row is None or not row.is_active or not verify_secret(partner_key, row.key_hash):
        _record("AUTH_FAIL", partner_code, request)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid partner credentials")

    _record("AUTH_OK", partner_code, request)
    return partner_code

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from larkspur.audit.store import AuditStore, get_audit_store
from larkspur.auth.schemas import TokenRequest, TokenResponse
from larkspur.auth.service import AuthService
from larkspur.config import get_settings
from larkspur.db.session import get_db

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/token", response_model=TokenResponse)
def issue_token(
    body: TokenRequest,
    request: Request,
    db: Session = Depends(get_db),
    audit: AuditStore = Depends(get_audit_store),
) -> TokenResponse:
    source_ip = request.client.host if request.client else "unknown"
    token = AuthService(db, audit).authenticate(body.email, body.password, source_ip)
    return TokenResponse(access_token=token, expires_in=get_settings().access_token_ttl_minutes * 60)

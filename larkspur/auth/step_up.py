"""Step-up verification for high-value transfers.

Transfers above the customer's step-up threshold need a one-time code sent to
the registered phone. The customer has three attempts per challenge; after the
third wrong code the challenge is burned and the customer's online banking is
locked for thirty minutes.
"""
import hmac
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from larkspur.auth.dependencies import get_current_user
from larkspur.db.session import get_db
from larkspur.models import Customer
from larkspur.notifications.service import Channel, NotificationService

router = APIRouter(prefix="/auth/step-up", tags=["auth"])

MAX_ATTEMPTS = 3
CODE_TTL = timedelta(minutes=5)
LOCKOUT = timedelta(minutes=30)

_challenges: dict[str, dict] = {}


class StepUpVerify(BaseModel):
    challenge_id: str = Field(min_length=16, max_length=64)
    code: str = Field(pattern=r"^\d{6}$")


@router.post("/challenges", status_code=status.HTTP_201_CREATED)
def start_challenge(user: Customer = Depends(get_current_user)) -> dict:
    challenge_id = secrets.token_urlsafe(24)
    code = f"{secrets.randbelow(1_000_000):06d}"
    _challenges[challenge_id] = {
        "customer_id": str(user.id),
        "code": code,
        "attempts": 0,
        "expires_at": datetime.now(timezone.utc) + CODE_TTL,
    }
    NotificationService().enqueue(str(user.id), Channel.SMS, "step_up_code", {"code": code})
    return {"challenge_id": challenge_id, "expires_in": int(CODE_TTL.total_seconds())}


@router.post("/verify")
def verify_challenge(
    body: StepUpVerify,
    user: Customer = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    challenge = _challenges.get(body.challenge_id)
    if challenge is None or challenge["customer_id"] != str(user.id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Unknown challenge")
    if challenge["expires_at"] < datetime.now(timezone.utc):
        _challenges.pop(body.challenge_id, None)
        raise HTTPException(status.HTTP_410_GONE, "Challenge expired")

    if not hmac.compare_digest(challenge["code"], body.code):
        challenge["attempts"] += 1
        if challenge["attempts"] >= MAX_ATTEMPTS:
            _challenges.pop(body.challenge_id, None)
            user.locked_until = datetime.now(timezone.utc) + LOCKOUT
            db.add(user)
            raise HTTPException(status.HTTP_423_LOCKED, "Too many wrong codes; online banking locked")
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Wrong code")

    _challenges.pop(body.challenge_id, None)
    return {"verified": True}

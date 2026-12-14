"""Merchant onboarding for the acquiring business."""
import logging
import re
import uuid
from dataclasses import dataclass
from decimal import Decimal

import httpx
from sqlalchemy.orm import Session

from larkspur.audit.store import AuditStore
from larkspur.core.errors import DomainError, ExternalServiceError
from larkspur.models import Account, Merchant
from larkspur.notifications.service import Channel, NotificationService

logger = logging.getLogger(__name__)

HIGH_RISK_MCCS = {"4829", "5967", "6051", "7995"}
SUPPORTED_COUNTRIES = {"US", "GB", "DE", "FR", "IN", "NL", "IE"}


@dataclass(frozen=True)
class OnboardingResult:
    merchant_id: uuid.UUID
    settlement_iban: str
    risk_score: int
    requires_manual_review: bool


def onboard_merchant(
    db: Session,
    registry: httpx.Client,
    notifications: NotificationService,
    audit: AuditStore,
    operator_id: str,
    company_number: str,
    country: str,
    contact_email: str,
    settlement_currency: str,
) -> OnboardingResult:
    # Fetch the company record from the business registry.
    try:
        response = registry.get(f"/companies/{country}/{company_number}")
        response.raise_for_status()
        record = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise ExternalServiceError("Business registry unavailable") from exc

    # Validate the registry record and our own inputs.
    if country not in SUPPORTED_COUNTRIES:
        raise DomainError(f"Country {country} is not supported")
    if record.get("status") != "active":
        raise DomainError("Company is not active in the registry")
    legal_name = (record.get("legal_name") or "").strip()
    if not legal_name:
        raise DomainError("Registry record has no legal name")
    mcc = str(record.get("sic_code", ""))[:4]
    if not re.fullmatch(r"\d{4}", mcc):
        raise DomainError("Registry record has no usable industry code")
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", contact_email):
        raise DomainError("Contact email is invalid")

    # Score the merchant's risk.
    risk_score = 10
    if mcc in HIGH_RISK_MCCS:
        risk_score += 50
    incorporated_years = int(record.get("years_trading", 0))
    if incorporated_years < 1:
        risk_score += 25
    elif incorporated_years < 3:
        risk_score += 10
    if record.get("has_insolvency_history"):
        risk_score += 30
    requires_review = risk_score >= 50

    # Create the settlement account and the merchant record.
    settlement = Account(
        customer_id=uuid.UUID(operator_id),
        iban=f"{country}00LARK{uuid.uuid4().int % 10**14:014d}",
        currency=settlement_currency,
        balance=Decimal("0.00"),
        available_balance=Decimal("0.00"),
    )
    db.add(settlement)
    db.flush()
    merchant = Merchant(
        legal_name=legal_name,
        mcc=mcc,
        country=country,
        settlement_account_id=settlement.id,
        is_active=not requires_review,
    )
    db.add(merchant)
    db.flush()

    # Tell the merchant and record the decision.
    template = "merchant_under_review" if requires_review else "merchant_welcome"
    notifications.enqueue(str(merchant.id), Channel.EMAIL, template, {"to": contact_email, "name": legal_name})
    audit.record(
        "admin.merchant_onboarded",
        actor_id=operator_id,
        merchant_id=str(merchant.id),
        risk_score=risk_score,
        manual_review=requires_review,
    )
    logger.info("Merchant onboarded", extra={"context": {"merchant_id": str(merchant.id), "risk": risk_score}})
    return OnboardingResult(merchant.id, settlement.iban, risk_score, requires_review)

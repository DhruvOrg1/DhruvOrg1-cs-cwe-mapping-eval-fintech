"""Client for the identity-verification provider used during onboarding.

We send the applicant's identity document details and selfie reference; the
provider answers with a match score and a decision. Every exchange is written
to a trace file so the onboarding team can investigate disputed decisions.
"""
import logging
from dataclasses import dataclass
from pathlib import Path

import httpx

from larkspur.config import get_settings
from larkspur.core.errors import ExternalServiceError

TRACE_PATH = Path("/var/log/larkspur/kyc-provider-trace.log")
PROVIDER_URL = "https://idv.example-provider.com/v4"


def _trace_log() -> logging.Logger:
    log = logging.getLogger("larkspur.kyc_trace")
    if not log.handlers:
        TRACE_PATH.parent.mkdir(parents=True, exist_ok=True)
        handler = logging.FileHandler(TRACE_PATH, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
        log.addHandler(handler)
        log.setLevel(logging.INFO)
        log.propagate = False
    return log


@dataclass(frozen=True)
class IdentityCheck:
    applicant_id: str
    full_name: str
    date_of_birth: str
    national_id: str
    document_number: str
    selfie_reference: str


def verify_identity(check: IdentityCheck, api_key: str) -> dict:
    settings = get_settings()
    headers = {"Authorization": f"Bearer {api_key}"}
    payload = {
        "name": check.full_name,
        "dob": check.date_of_birth,
        "national_id": check.national_id,
        "document_number": check.document_number,
        "selfie_ref": check.selfie_reference,
    }
    _trace_log().info(f"REQUEST applicant={check.applicant_id} headers={headers} payload={payload}")
    try:
        with httpx.Client(base_url=PROVIDER_URL, timeout=settings.http_timeout_seconds) as client:
            response = client.post("/verifications", json=payload, headers=headers)
            response.raise_for_status()
            result = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise ExternalServiceError("Identity provider unavailable") from exc
    _trace_log().info(f"RESPONSE applicant={check.applicant_id} decision={result.get('decision')}")
    return result

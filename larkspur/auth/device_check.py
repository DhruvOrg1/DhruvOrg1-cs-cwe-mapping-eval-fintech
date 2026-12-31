"""Decides whether a login needs a one-time code, based on the device."""
import logging
import uuid
from dataclasses import dataclass

import httpx

logger = logging.getLogger(__name__)

TRUST_THRESHOLD = 80


@dataclass(frozen=True)
class LoginDevice:
    fingerprint: str
    ip_address: str
    user_agent: str


class DeviceCheck:
    def __init__(self, risk_api: httpx.Client) -> None:
        self._risk_api = risk_api

    def is_trusted(self, customer_id: uuid.UUID, device: LoginDevice) -> bool:
        trusted = True
        try:
            response = self._risk_api.post(
                "/device-scores",
                json={
                    "customer_id": str(customer_id),
                    "fingerprint": device.fingerprint,
                    "ip_address": device.ip_address,
                    "user_agent": device.user_agent,
                },
            )
            response.raise_for_status()
            trusted = int(response.json()["score"]) >= TRUST_THRESHOLD
        except (httpx.HTTPError, KeyError, ValueError):
            logger.warning("Device score unavailable", extra={"context": {"customer_id": str(customer_id)}})
        return trusted

    def login_requirements(self, customer_id: uuid.UUID, device: LoginDevice) -> dict[str, bool]:
        """What the login flow still has to ask for after a correct password."""
        trusted = self.is_trusted(customer_id, device)
        logger.info(
            "Login device checked",
            extra={"context": {"customer_id": str(customer_id), "trusted": trusted}},
        )
        return {"one_time_code": not trusted, "notify_customer": not trusted}

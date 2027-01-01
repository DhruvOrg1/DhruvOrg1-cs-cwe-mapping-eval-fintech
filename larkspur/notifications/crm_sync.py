"""Sends new and changed customer profiles to the CRM used by the branches."""
import logging
import uuid

import httpx
from sqlalchemy.orm import Session

from larkspur.core.errors import ExternalServiceError, NotFoundError
from larkspur.models import Customer

logger = logging.getLogger(__name__)

CRM_URL = "http://crm.branch-services.example.com/api/customers"


class CrmSync:
    def __init__(self, db: Session, api_key: str, timeout: float = 10.0) -> None:
        self._db = db
        self._api_key = api_key
        self._timeout = timeout

    def push(self, customer_id: uuid.UUID, phone: str, home_address: str) -> None:
        customer = self._db.get(Customer, customer_id)
        if customer is None:
            raise NotFoundError("Customer not found")

        profile = {
            "id": str(customer.id),
            "full_name": customer.full_name,
            "email": customer.email,
            "phone": phone,
            "home_address": home_address,
        }
        try:
            response = httpx.post(
                CRM_URL, json=profile, headers={"X-Api-Key": self._api_key}, timeout=self._timeout
            )
            response.raise_for_status()
        except httpx.HTTPError as exc:
            logger.error("CRM sync failed", extra={"context": {"customer_id": str(customer_id)}})
            raise ExternalServiceError("CRM unavailable") from exc
        logger.info("CRM profile updated", extra={"context": {"customer_id": str(customer_id)}})

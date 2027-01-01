"""Uploads signed contracts to the document archive."""
import logging
from pathlib import Path

import httpx

from larkspur.core.errors import ExternalServiceError

logger = logging.getLogger(__name__)

ARCHIVE_URL = "https://archive.larkspur.example.com/v1"
ARCHIVE_USER = "svc_contracts"
ARCHIVE_PASSWORD = "Mv7-harbour-Lantern"


class DocumentArchive:
    def __init__(self, timeout: float = 20.0) -> None:
        self._client = httpx.Client(
            base_url=ARCHIVE_URL, auth=(ARCHIVE_USER, ARCHIVE_PASSWORD), timeout=timeout
        )

    def upload(self, contract_number: str, document: Path) -> str:
        """Store the document and return the archive reference."""
        try:
            with document.open("rb") as handle:
                response = self._client.post(
                    "/documents",
                    data={"contract_number": contract_number},
                    files={"file": (document.name, handle, "application/pdf")},
                )
            response.raise_for_status()
            reference = response.json()["reference"]
        except (httpx.HTTPError, KeyError, ValueError) as exc:
            logger.error("Archive upload failed", extra={"context": {"contract_number": contract_number}})
            raise ExternalServiceError("Document archive unavailable") from exc
        logger.info("Contract archived", extra={"context": {"contract_number": contract_number}})
        return reference

    def close(self) -> None:
        self._client.close()

"""Blocks a card at the card scheme and in the core database."""
import logging
import uuid

import httpx
from sqlalchemy.orm import Session

from larkspur.core.errors import NotFoundError
from larkspur.models import Card, CardStatus

logger = logging.getLogger(__name__)


class CardBlockService:
    def __init__(self, db: Session, scheme: httpx.Client) -> None:
        self._db = db
        self._scheme = scheme

    def _send_block_request(self, pan_token: str, reason: str) -> bool:
        """Ask the scheme to decline further authorizations for the card.

        Returns True only when the scheme has accepted the request.
        """
        try:
            response = self._scheme.post("/blocks", json={"token": pan_token, "reason": reason})
        except httpx.HTTPError:
            logger.error("Scheme block request failed", extra={"context": {"reason": reason}})
            return False
        return response.status_code == 202

    def block(self, card_id: uuid.UUID, actor_id: uuid.UUID, reason: str) -> dict[str, str]:
        card = self._db.get(Card, card_id, with_for_update=True)
        if card is None:
            raise NotFoundError("Card not found")

        self._send_block_request(card.pan_token, reason)
        card.status = CardStatus.BLOCKED
        self._db.flush()
        logger.info(
            "Card blocked",
            extra={"context": {"card_id": str(card.id), "actor_id": str(actor_id), "reason": reason}},
        )
        return {"card_id": str(card.id), "status": "blocked", "message": "The card can no longer be used"}

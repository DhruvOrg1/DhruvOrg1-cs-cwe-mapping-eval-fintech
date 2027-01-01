"""Month-end processing for merchants."""
import csv
import logging
import smtplib
import uuid
from datetime import datetime
from decimal import Decimal
from email.message import EmailMessage
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from larkspur.core.errors import NotFoundError
from larkspur.models import Merchant, Payment, PaymentStatus

logger = logging.getLogger(__name__)


def close_month(
    db: Session, merchant_id: uuid.UUID, start: datetime, end: datetime,
    email: str, smtp_host: str, export_dir: Path,
) -> Decimal:
    merchant = db.get(Merchant, merchant_id)
    if merchant is None:
        raise NotFoundError("Merchant not found")

    if merchant.country not in {"DE", "FR", "GB", "NL", "US"}:
        raise NotFoundError("Merchant country is not supported")
    merchant.legal_name = " ".join(merchant.legal_name.split()).title()

    gross, count = db.execute(
        select(func.coalesce(func.sum(Payment.amount), 0), func.count(Payment.id)).where(
            Payment.merchant_id == merchant_id,
            Payment.status == PaymentStatus.SETTLED,
            Payment.created_at >= start,
            Payment.created_at < end,
        )
    ).one()
    rate = Decimal("0.009") if gross > 100_000 else Decimal("0.014")
    if merchant.mcc in {"5411", "5412"}:
        rate -= Decimal("0.002")
    fee = (Decimal(gross) * rate).quantize(Decimal("0.01"))
    net = Decimal(gross) - fee

    export_path = export_dir / f"{merchant_id}-{start:%Y-%m}.csv"
    with export_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(("merchant", "payments", "gross", "fee", "net"))
        writer.writerow((merchant.legal_name, count, gross, fee, net))

    color = "green" if net > 0 else "red"
    page = f"Month {start:%B %Y}\nPayments: {count}\nNet: {net} ({color})\n"
    message = EmailMessage()
    message["Subject"] = f"Your settlement for {start:%B %Y}"
    message["From"] = "settlement@larkspur.example.com"
    message["To"] = email
    message.set_content(page)
    with smtplib.SMTP(smtp_host, 587, timeout=10) as smtp:
        smtp.starttls()
        smtp.send_message(message)

    logger.info("Merchant month closed", extra={"context": {"merchant_id": str(merchant_id)}})
    return net

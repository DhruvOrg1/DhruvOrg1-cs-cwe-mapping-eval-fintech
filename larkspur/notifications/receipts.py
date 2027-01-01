"""Emails a receipt to the customer after a card payment."""
import smtplib
import uuid
from email.message import EmailMessage

from sqlalchemy.orm import Session

from larkspur.core.errors import NotFoundError
from larkspur.models import Account, Customer, Payment

SENDER = "receipts@larkspur.example.com"


class ReceiptMailer:
    def __init__(self, db: Session, smtp_host: str, smtp_port: int = 587) -> None:
        self._db = db
        self._smtp_host = smtp_host
        self._smtp_port = smtp_port

    def _compose(self, payment: Payment, customer: Customer) -> EmailMessage:
        message = EmailMessage()
        message["Subject"] = f"Your receipt for {payment.amount} {payment.currency}"
        message["From"] = SENDER
        message["To"] = customer.email
        message.set_content(
            f"Dear {customer.full_name},\n\nWe have received your payment of "
            f"{payment.amount} {payment.currency}.\nReference: {payment.psp_reference}\n"
        )
        return message

    def send(self, payment_id: uuid.UUID) -> None:
        payment = self._db.get(Payment, payment_id)
        if payment is None:
            raise NotFoundError("Payment not found")
        account = self._db.get(Account, payment.account_id)
        customer = self._db.get(Customer, account.customer_id)
        message = self._compose(payment, customer)
        try:
            with smtplib.SMTP(self._smtp_host, self._smtp_port, timeout=10) as smtp:
                smtp.starttls()
                smtp.send_message(message)
        except (smtplib.SMTPException, OSError):
            pass

import uuid
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from larkspur.accounts.repository import AccountRepository
from larkspur.core.errors import ConflictError, NotFoundError
from larkspur.core.money import quantize
from larkspur.models import Merchant, Payment, PaymentStatus, Refund
from larkspur.payments.psp_client import PspClient


class PaymentService:
    def __init__(self, db: Session, psp: PspClient) -> None:
        self._db = db
        self._psp = psp

    def pay_merchant(
        self, customer_id: uuid.UUID, account_id: uuid.UUID, merchant_id: uuid.UUID,
        amount: Decimal, currency: str, idempotency_key: str,
    ) -> Payment:
        account = AccountRepository(self._db).get_owned(customer_id, account_id)
        merchant = self._db.get(Merchant, merchant_id)
        if merchant is None or not merchant.is_active:
            raise NotFoundError("Merchant not found")

        payment = Payment(
            account_id=account.id,
            merchant_id=merchant.id,
            amount=quantize(amount, currency),
            currency=currency,
            idempotency_key=idempotency_key,
            status=PaymentStatus.PROCESSING,
        )
        self._db.add(payment)
        self._db.flush()
        # If the capture raises, the request session rolls back and the
        # PROCESSING row is never committed.
        payment.psp_reference = self._psp.capture(str(payment.id), payment.amount, currency)
        payment.status = PaymentStatus.SETTLED
        return payment

    def refund(self, payment_id: uuid.UUID, amount: Decimal, reason: str) -> Refund:
        payment = self._db.get(Payment, payment_id, with_for_update=True)
        if payment is None:
            raise NotFoundError("Payment not found")
        if payment.status != PaymentStatus.SETTLED or payment.psp_reference is None:
            raise ConflictError("Only settled payments can be refunded")

        already_refunded = self._db.scalar(
            select(func.coalesce(func.sum(Refund.amount), 0)).where(Refund.payment_id == payment.id)
        )
        amount = quantize(amount, payment.currency)
        if already_refunded + amount > payment.amount:
            raise ConflictError("Refund exceeds the captured amount")

        refund = Refund(payment_id=payment.id, amount=amount, reason=reason)
        self._db.add(refund)
        self._db.flush()
        self._psp.refund(payment.psp_reference, amount)
        if already_refunded + amount == payment.amount:
            payment.status = PaymentStatus.REFUNDED
        return refund

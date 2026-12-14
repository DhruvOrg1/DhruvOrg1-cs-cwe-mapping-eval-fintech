"""Pays supplier invoices for business customers.

Flow: reserve the funds on the customer's account, capture the payment with
the PSP, then mark the invoice paid and release the reservation into a
posted debit.
"""
import uuid
from dataclasses import dataclass
from decimal import Decimal

from larkspur.core.errors import ConflictError, InsufficientFundsError, NotFoundError
from larkspur.db.session import session_scope
from larkspur.models import Account, Payment, PaymentStatus
from larkspur.payments.psp_client import PspClient


@dataclass(frozen=True)
class InvoicePayment:
    payment_id: uuid.UUID
    account_id: uuid.UUID
    amount: Decimal
    currency: str


class InvoiceSettlementService:
    def __init__(self, psp: PspClient) -> None:
        self._psp = psp

    def settle(self, invoice: InvoicePayment) -> str:
        with session_scope() as db:
            payment = db.get(Payment, invoice.payment_id, with_for_update=True)
            account = db.get(Account, invoice.account_id, with_for_update=True)
            if payment is None or account is None:
                raise NotFoundError("Invoice payment or account not found")
            if payment.status != PaymentStatus.PENDING:
                raise ConflictError("Invoice is already being settled")
            if account.available_balance < invoice.amount:
                raise InsufficientFundsError("Insufficient funds for invoice")
            account.available_balance -= invoice.amount
            payment.status = PaymentStatus.PROCESSING

        psp_reference = self._psp.capture(str(invoice.payment_id), invoice.amount, invoice.currency)

        with session_scope() as db:
            payment = db.get(Payment, invoice.payment_id, with_for_update=True)
            account = db.get(Account, invoice.account_id, with_for_update=True)
            account.balance -= invoice.amount
            payment.psp_reference = psp_reference
            payment.status = PaymentStatus.SETTLED
        return psp_reference

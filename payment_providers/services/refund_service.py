"""
Refund Service - Handles payment refunds
Supports full and partial refunds
"""

import inspect
import logging
import re
import uuid
from collections.abc import Callable
from datetime import timedelta
from decimal import Decimal
from typing import Any

from django.conf import settings
from django.db import OperationalError, transaction
from django.db.models import Sum
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.utils.translation import gettext_lazy as _
from djmoney.money import Money

from core.utils.currency_helpers import get_currency_decimal_places
from orders.services.refund_totals import (
    is_paid,
    lock_for_refund,
    record_refunded,
    refund_totals,
)
from payment_providers.models import PaymentIntent, PaymentTransaction

logger = logging.getLogger(__name__)


class RefundService:
    """
    Service for processing payment refunds
    """

    @staticmethod
    def _callable_accepts_kwarg(func: Any, name: str) -> bool:
        """Return True if ``func`` can be called with keyword ``name``.

        True when the signature declares a parameter of that name or accepts
        arbitrary ``**kwargs``. Defaults to True if the signature can't be
        introspected (e.g. a C-extension or heavily wrapped callable), so we
        don't strip a kwarg a provider might actually accept.
        """
        try:
            params = inspect.signature(func).parameters
        except (TypeError, ValueError):
            return True
        if name in params:
            return True
        return any(p.kind is inspect.Parameter.VAR_KEYWORD for p in params.values())

    @staticmethod
    def validate_refund_amount(
        original_transaction: PaymentTransaction, refund_amount: Decimal
    ) -> tuple[bool, str]:
        """
        Validate refund amount against original transaction

        Args:
            original_transaction: Original payment transaction
            refund_amount: Amount to refund

        Returns:
            Tuple of (is_valid: bool, message: str)
        """
        # Normalise to a Decimal. Callers pass either a Money (full-refund
        # default is original_transaction.amount) or a bare Decimal (the
        # allocator/POS pass `<Money>.amount`). Comparing a Money against a
        # Decimal/int raises moneyed.MoneyComparisonError — which, caught by
        # create_refund's broad except, silently turned every gateway refund
        # into a generic failure. Compare like with like.
        if isinstance(refund_amount, Money):
            refund_amount = refund_amount.amount

        if refund_amount <= 0:
            return False, _("Refund amount must be greater than zero")

        # Capacity is PER CAPTURE ROW, not per order (invariant I3:
        # sum(refunds) <= sum(captures) for each tender row).
        #
        # The previous filter keyed on (provider_account, order), which is wrong
        # in both directions: refunds against a DIFFERENT charge on the same
        # provider account ate this transaction's capacity, and gift card
        # refunds — which carry provider_account=None — were not counted at all,
        # so a gift card leg could be refunded repeatedly.
        #
        # `pending` counts as well as `completed`: two concurrent refunds must
        # not both be told the same capacity is free.
        already_refunded = PaymentTransaction.objects.filter(
            parent_transaction=original_transaction,
            transaction_type="refund",
            status__in=("pending", "completed"),
        ).aggregate(total=Sum("amount"))["total"] or Decimal("0")

        # Check if refund amount exceeds available amount. Use the Decimal
        # component of the captured Money so this is a Decimal-vs-Decimal
        # comparison (already_refunded is a Decimal aggregate).
        available_for_refund = original_transaction.amount.amount - already_refunded
        if refund_amount > available_for_refund:
            return False, _(
                "Refund amount ({amount}) exceeds available amount ({available})"
            ).format(amount=refund_amount, available=available_for_refund)

        return True, ""

    @staticmethod
    def create_refund(
        original_transaction: PaymentTransaction,
        refund_amount: Decimal | None = None,
        reason: str = "",
        metadata: dict[str, Any] | None = None,
        idempotency_key: str | int | None = None,
        remember: dict[str, Any] | None = None,
    ) -> tuple[bool, PaymentTransaction | None, str]:
        """
        Refund a payment through its provider. See ``pay_out`` for how that is kept safe.

        Args:
            original_transaction: Original payment transaction to refund
            refund_amount: Amount to refund (None for full refund)
            reason: Reason for refund
            metadata: Additional metadata
            idempotency_key: Stable identifier for THIS logical refund attempt: the ID of the
                ``Refund``. A second call with the same one continues the first instead of paying
                again. Without it, every call is a refund of its own.
            remember: Saved with the transaction. The provider does not get it.

        Returns:
            Whether it was paid, the refund transaction, and a message. The transaction is also
            returned if it is unclear whether the provider has paid. It is "pending" then.
        """
        if original_transaction.status != "completed":
            return False, None, _("Only successful payments can be refunded")

        if original_transaction.transaction_type not in ("charge", "capture"):
            return False, None, _("Only charge transactions can be refunded")

        # `is None`, not truthiness: a Decimal("0") must fall through to validation (and be
        # rejected as non-positive), not be silently promoted to a full refund.
        if refund_amount is None:
            refund_amount = original_transaction.amount
        if isinstance(refund_amount, Money):
            refund_amount = refund_amount.amount
        refund_amount = Decimal(refund_amount)
        # settlement_amount is denominated in the ORDER currency. Cross-currency conversion is
        # out of scope: single-currency stores have the same tender and order currency.
        settlement_currency = (
            original_transaction.settlement_amount or original_transaction.amount
        ).currency

        if idempotency_key is not None:
            transaction_id = f"rfnd:{original_transaction.transaction_id}:{idempotency_key}"
        else:
            transaction_id = f"rfnd_{uuid.uuid4().hex[:16]}"

        def check() -> str:
            if idempotency_key is not None and is_paid(idempotency_key):
                return _("This refund is paid.")
            # Locked by now, so the capacity cannot change until the refund is reserved
            payment = PaymentTransaction.objects.select_for_update().get(pk=original_transaction.pk)
            return RefundService.validate_refund_amount(payment, refund_amount)[1]

        provider_account = original_transaction.provider_account
        try:
            # The account decrypts its credentials and applies the sandbox guard
            provider = provider_account.get_provider_instance()
        except Exception as e:
            logger.exception(f"Could not load the provider of {original_transaction.pk}")
            return False, None, _("Refund processing error: {error}").format(error=str(e))

        # Providers are pluggable, and some do not accept `metadata`. Without it they get no key,
        # so sending a refund again could pay it again. Airwallex takes it in another method.
        accepts = RefundService._callable_accepts_kwarg
        pay, payment_argument = provider.refund, "transaction_id"
        other = getattr(type(provider), "refund_payment", None)
        if not accepts(pay, "metadata") and other and accepts(other, "metadata"):
            pay, payment_argument = provider.refund_payment, "payment_intent_id"
        slug = provider_account.component.slug if provider_account.component_id else ""
        repeatable = accepts(pay, "metadata")
        # Whether these two look at the key they are sent is not certain
        sure = slug not in ("razorpay", "revolut") or getattr(provider, "repeats_refunds", False)
        if not repeatable:
            logger.warning(
                "Provider %s refund() does not accept a `metadata` argument; sending refund "
                "without an idempotency key. Update the provider to the base "
                "refund(transaction_id, amount, reason, metadata) contract so retried refunds "
                "cannot double-pay.",
                provider_account.component.slug,
            )

        def call(refund: PaymentTransaction) -> dict[str, Any]:
            key = refund.metadata["provider_key"]
            # A Decimal, not a float: float risks drift when it is converted to minor units
            data = {
                payment_argument: original_transaction.provider_transaction_id,
                "amount": refund_amount,
                # As it was sent the first time. Some providers refuse a key with other content
                "reason": refund.metadata["refund_reason"],
            }
            if repeatable:
                # Providers read one or the other
                data["metadata"] = {**(metadata or {}), "idempotency_key": key, "refund_id": key}
            return pay(**data)

        return RefundService.pay_out(
            call,
            order_id=original_transaction.order_id,
            transaction_id=transaction_id,
            amount=Money(refund_amount, original_transaction.amount.currency),
            settlement=Money(refund_amount, settlement_currency),
            repeatable=repeatable and sure,
            check=check,
            metadata={
                **(metadata or {}),
                **(remember or {}),
                "original_transaction_id": original_transaction.transaction_id,
                "refund_reason": reason,
            },
            provider_account=provider_account,
            # There is no capacity for each payment without this
            parent_transaction=original_transaction,
            tender_type=original_transaction.tender_type,
            customer_name=original_transaction.customer_name,
            customer_email=original_transaction.customer_email,
        )

    # Providers forget the key of a request, Stripe after 24 hours. Then it would pay again.
    REPEATABLE_FOR = timedelta(hours=20)

    # Answers that are certainly a refusal. After anything else, also a text that nobody knows
    # yet, the provider may have paid.
    REFUSED = re.compile(
        r"insufficient (available )?(funds|balance)|not enough (funds|balance)"
        r"|already (been )?(fully )?refunded|fully[ _]refunded|REFUND_AMOUNT_EXCEEDED"
        r"|greater than (the )?(unrefunded|remaining|available)|exceeds (the )?(available|remaining)"
        r"|has been (disputed|charged back)|no such (payment|charge)"
        r"|\b4(?!08|09|29)\d\d Client Error"
        # The provider has a refund, and that has failed
        r"|^Refund (status: )?(rejected|failed|cancell?ed)$"
        # PayPal
        r"|must be less than or equal to the capture amount|over the time limit to perform a refund"
        r"|cannot (initiate a|do a) refund|you cannot refund this|maximum number of refund attempts"
        r"|must be in the same currency as|account is (locked|restricted)"
        r"|payer account cannot be used|partial refunds cannot be offered"
        r"|only be processed by the API caller|do not have permission to|resource ID does not exist",
        re.IGNORECASE,
    )
    # The provider still works on the same request, whatever else it says
    IN_PROGRESS = re.compile(r"idempoten|in[ -]progress|being processed|already processing", re.I)
    REFUSED_CODES = (
        # These come before anything is sent
        "PAYMENT_LOOKUP_FAILED",
        "CURRENCY_UNKNOWN",
        "AMOUNT_UNKNOWN",
    )

    @classmethod
    def is_refusal(cls, answer: dict[str, Any]) -> bool:
        """Whether an answer that is no success says for certain that nothing was paid."""
        message = str(answer.get("message") or answer.get("error") or "")
        if cls.IN_PROGRESS.search(message):
            return False
        if "outcome_unknown" in answer:
            return not answer["outcome_unknown"]
        return answer.get("error_code") in cls.REFUSED_CODES or bool(cls.REFUSED.search(message))

    @staticmethod
    def _is_other_amount(answer: Any, asked: Money) -> bool:
        """Whether a provider says that it has paid another amount. It can be text or a float."""
        try:
            unit = Decimal(1).scaleb(-get_currency_decimal_places(str(asked.currency)))
            said = abs(Decimal(str(answer))).quantize(unit)
        except ArithmeticError:  # Nothing that can be read
            return False
        return bool(said) and said != asked.amount.quantize(unit)

    @classmethod
    def pay_out(
        cls,
        call: Callable[[PaymentTransaction], dict[str, Any]],
        *,
        order_id,
        transaction_id: str,
        amount: Money,
        settlement: Money,
        repeatable: bool,
        check: Callable[[], str],
        metadata: dict[str, Any],
        **fields,
    ) -> tuple[bool, PaymentTransaction | None, str]:
        """
        Let a provider pay back money, so that it is recorded whatever goes wrong.

        The refund is saved as "pending" before the provider is asked, and counts as paid from
        then on. If the answer is lost, or cannot be recorded, it stays like that. Calling this
        again with the same ``transaction_id`` continues it. The provider gets the same key as
        before, so it does not pay twice.

        Args:
            call: Asks the provider. Gets the transaction, with the key in ``metadata``.
            order_id: The order, if there is one
            transaction_id: The ID of this refund
            amount: How much, in the currency of the payment
            settlement: How much, in the currency of the order
            repeatable: Whether the provider gets the key
            check: Returns why the payment cannot be refunded, or nothing. The payments of the
                order are locked.
            metadata, fields: For the transaction

        Returns:
            The same as ``create_refund``
        """
        # "durable": it must be in the database before the provider is asked
        with transaction.atomic(durable=True):
            order = lock_for_refund(order_id) if order_id else None
            refund = PaymentTransaction.objects.filter(transaction_id=transaction_id).first()
            if refund and refund.status in ("pending", "completed") and refund.amount != amount:
                return False, refund, cls.settle_message(refund)
            if refund and refund.status == "completed":
                return True, refund, _("Refund already processed")
            if refund and refund.status == "pending":
                if not cls.can_repeat(refund):
                    return False, refund, cls.settle_message(refund)
                refund.metadata["attempts"] += 1
                refund.save(update_fields=["metadata", "updated_at"])
            else:
                problem = check()
                if not problem and order:
                    left = refund_totals(order).left
                    if settlement.amount > left:
                        problem = _("Only {left} of this order is left to refund.").format(
                            left=Money(left, settlement.currency)
                        )
                if problem:
                    return False, None, problem
                refund = refund or PaymentTransaction(transaction_id=transaction_id)
                for name, value in fields.items():
                    setattr(refund, name, value)
                refund.order = order
                refund.transaction_type = "refund"
                refund.status = "pending"
                refund.amount, refund.settlement_amount = amount, settlement
                refund.error_message = ""
                refund.metadata = {
                    **metadata,
                    # Random and short: stores can share an account at a provider, and some
                    # providers cut long keys
                    "provider_key": f"rfnd_{uuid.uuid4().hex[:16]}",
                    "repeatable": repeatable,
                    "attempts": 1,
                    "sent_at": timezone.now().isoformat(),
                }
                refund.save()

        try:
            answer = call(refund)
            if not isinstance(answer, dict):
                raise TypeError(f"The provider answered {answer!r}")
        except NotImplementedError as e:
            answer = {"success": False, "message": str(e), "outcome_unknown": False}
        except Exception as e:
            logger.exception(f"No answer to refund {transaction_id}")
            answer = {"success": False, "message": str(e), "outcome_unknown": True}
        return cls.record_answer(refund, answer)

    @classmethod
    def record_answer(
        cls, refund: PaymentTransaction, answer: dict[str, Any], by_staff: bool = False
    ) -> tuple[bool, PaymentTransaction | None, str]:
        """
        Record what a provider said about a pending refund.

        Args:
            refund: The pending refund transaction
            answer: What ``refund()`` of the provider returned
            by_staff: Whether staff say so, who have looked in the dashboard of the provider

        Returns:
            The same as ``create_refund``
        """
        # Some providers report a refund that has failed as a success
        bad = ("FAILED", "CANCELLED", "CANCELED")
        failed = str(answer.get("status") or "").upper() in bad and answer.get("success")
        paid = bool(answer.get("success")) and not failed
        message = str(answer.get("message") or answer.get("error") or _("Refund failed"))
        if paid and cls._is_other_amount(answer.get("amount"), refund.amount):
            paid, message = False, f"The provider says that it has paid {answer['amount']}"
        refund.provider_response = PaymentIntent._json_safe(answer)
        # If it was sent before, "no" does not say what happened then. "Already refunded" could even
        # have been us.
        first = refund.metadata.get("attempts", 1) == 1
        refused = first and not answer.get("success") and cls.is_refusal(answer)
        certain = paid or failed or by_staff or refused
        if not certain:
            refund.error_message = message
            refund.save(update_fields=["provider_response", "error_message", "updated_at"])
            return False, refund, cls.settle_message(refund)

        if paid:
            refund.status, refund.completed_at = "completed", timezone.now()
            refund.provider_transaction_id = (
                answer.get("provider_refund_id") or answer.get("refund_id") or ""
            )
        else:
            refund.status, refund.error_message = "failed", message
        changed = ["status", "completed_at", "provider_transaction_id", "provider_response"]
        changed += ["error_message", "updated_at"]
        if not cls._save_answer(refund, changed, paid):
            return False, None, message

        if getattr(settings, "SPWIG_IS_HQ", False):
            try:
                from core.models import SalesBellEvent

                SalesBellEvent.log_refund(refund)
            except Exception as e:
                logger.error(f"Failed to log sales bell refund event: {e}")
        logger.info(f"Refund {refund.transaction_id} of {refund.amount} was paid")
        return True, refund, _("Refund processed successfully")

    @classmethod
    def _save_answer(cls, refund: PaymentTransaction, changed: list[str], paid: bool) -> bool:
        """Save a refund that is settled, and its order. Returns whether it counts as paid."""
        for _attempt in range(3):
            try:
                with transaction.atomic():
                    order = lock_for_refund(refund.order_id) if refund.order_id else None
                    now = PaymentTransaction.objects.select_for_update().get(pk=refund.pk).status
                    if now == "completed" or (now == "failed" and not paid):  # Staff were faster
                        return now == "completed"
                    before = refund_totals(order) if order else None
                    refund.save(update_fields=changed)
                    if order and paid:
                        record_refunded(order, before.refunded + refund.settlement_amount.amount)
                        if now == "failed":
                            cls._tell_staff(order, refund)
                return paid
            except OperationalError:
                # The database has stopped this because of a deadlock, or the connection is gone
                logger.exception(f"Trying to save refund {refund.transaction_id} again")
            except Exception:
                logger.exception(f"Could not update the order of refund {refund.transaction_id}")
                break
        # Something that reacts to the order failed. Keep at least that the money is gone:
        # refund_totals() counts it, and Refund.execute() corrects the order.
        refund.save(update_fields=changed)
        return paid

    @staticmethod
    def _tell_staff(order, refund: PaymentTransaction) -> None:
        """Say on an order that a refund was paid that counted as failed."""
        from orders.models import OrderNote

        OrderNote.objects.create(
            order=order,
            note=_(
                "The payment provider has paid back {amount} after all. Check whether the customer "
                "got this money twice."
            ).format(amount=refund.amount),
            is_customer_note=False,
        )

    @classmethod
    def can_repeat(cls, refund: PaymentTransaction) -> bool:
        """Whether a pending refund can be sent to the provider again without paying twice."""
        sent_at = parse_datetime(refund.metadata.get("sent_at", ""))
        return bool(
            refund.metadata.get("repeatable")
            and sent_at
            and timezone.now() - sent_at < cls.REPEATABLE_FOR
        )

    @classmethod
    def settle_message(cls, refund: PaymentTransaction) -> str:
        """Tell staff what to do about a refund that the provider may have paid."""
        message = _("It is not clear whether the payment provider has paid back {amount}.").format(
            amount=refund.amount
        )
        if refund.error_message:
            message = f"{message} " + _("It said: {answer}.").format(
                answer=refund.error_message.rstrip(". ")
            )
        if cls.can_repeat(refund):
            advice = _("Refund the same amount again. It will not be paid twice.")
        else:
            advice = _(
                "Look in the dashboard of the provider. Then choose in the list of refunds "
                "whether it was paid."
            )
        return f"{message} {advice}"

    @staticmethod
    def get_refund_status(refund_transaction: PaymentTransaction) -> dict[str, Any]:
        """
        Return the recorded status of a refund.

        Reads Spwig's own PaymentTransaction record rather than polling the
        provider: no payment provider implements a refund-status endpoint, and
        the refund row already carries the authoritative result written when the
        refund was created. The previous version handed the account model to
        ``provider_class(...)`` and then called a ``get_refund_status()`` that no
        provider defines — so it raised on every call (TypeError at construction,
        AttributeError if it had got that far).

        Args:
            refund_transaction: Refund transaction

        Returns:
            Dict with refund status information
        """
        if refund_transaction.transaction_type != "refund":
            return {"success": False, "error": _("Transaction is not a refund")}

        amount = refund_transaction.amount
        return {
            "success": True,
            "status": refund_transaction.status,
            "amount": amount.amount,
            "currency": str(amount.currency),
            "reason": (refund_transaction.metadata or {}).get("refund_reason", ""),
            "provider_refund_id": refund_transaction.provider_transaction_id,
            "provider_data": refund_transaction.provider_response,
        }

    @staticmethod
    def get_refundable_amount(transaction: PaymentTransaction) -> Decimal:
        """
        Calculate how much of a transaction can still be refunded

        Args:
            transaction: Payment transaction

        Returns:
            Amount available for refund
        """
        # "completed" is the live status vocabulary ("succeeded" is not in
        # STATUS_CHOICES); "charge" and "capture" are both refundable tender
        # rows — mirror create_refund's guards.
        if transaction.status != "completed" or transaction.transaction_type not in (
            "charge",
            "capture",
        ):
            return Decimal("0")

        # Calculate already refunded amount
        already_refunded = PaymentTransaction.objects.filter(
            provider_account=transaction.provider_account,
            order=transaction.order,
            transaction_type="refund",
            status="completed",
        ).aggregate(total=Sum("amount"))["total"] or Decimal("0")

        # Decimal-vs-Decimal: transaction.amount is Money, already_refunded a
        # Decimal aggregate.
        return max(Decimal("0"), transaction.amount.amount - already_refunded)

    @staticmethod
    def get_refund_history(order) -> list:
        """
        Get all refunds for an order

        Args:
            order: Order instance

        Returns:
            List of refund transactions
        """
        return PaymentTransaction.objects.filter(order=order, transaction_type="refund").order_by(
            "-created_at"
        )

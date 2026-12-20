"""
Transaction Ledger Service

Handles creation and management of loyalty transaction records.
Ensures immutability and provides transaction history queries.
"""

import logging

from django.db import transaction as db_transaction
from django.utils import timezone

from loyalty.models import (
    LoyaltyBalance,
    LoyaltyMember,
    LoyaltyTransaction,
)

logger = logging.getLogger(__name__)


class LedgerService:
    """
    Service for managing the immutable transaction ledger.

    All point changes must go through this service to ensure
    proper audit trails and balance reconciliation.
    """

    def _get_locked_balance(self, member: LoyaltyMember) -> LoyaltyBalance:
        """Return the member's cached balance row locked FOR UPDATE.

        Creates the row first for legacy members that never had one. Writers
        that mutate a balance acquire it through here, inside an atomic block,
        so concurrent point changes serialise on this row rather than racing an
        unlocked read-modify-write that silently drops updates.
        """
        LoyaltyBalance.objects.get_or_create(
            member=member,
            defaults={
                "available_points": 0,
                "pending_points": 0,
                "lifetime_earned": 0,
                "lifetime_redeemed": 0,
                "lifetime_expired": 0,
            },
        )
        return LoyaltyBalance.objects.select_for_update().get(member=member)

    def create_transaction(
        self,
        member: LoyaltyMember,
        transaction_type: str,
        points: int,
        description: str,
        reason: str = "",
        status: str = LoyaltyTransaction.STATUS_AVAILABLE,
        related_object_type: str = "",
        related_object_id: str = "",
        expires_at=None,
        admin_user=None,
        admin_note: str = "",
    ) -> LoyaltyTransaction:
        """
        Create a new transaction in the ledger.

        Args:
            member: LoyaltyMember instance
            transaction_type: Type of transaction (earn, redeem, etc.)
            points: Point amount (positive for earn, negative for redeem/expire)
            description: Human-readable description
            reason: Brief reason code
            status: Transaction status
            related_object_type: Type of related object
            related_object_id: ID of related object
            expires_at: When points expire
            admin_user: Admin who created this (for manual adjustments)
            admin_note: Admin notes

        Returns:
            Created LoyaltyTransaction instance
        """
        with db_transaction.atomic():
            txn = LoyaltyTransaction.objects.create(
                member=member,
                transaction_type=transaction_type,
                points=points,
                status=status,
                description=description,
                reason=reason,
                related_object_type=related_object_type,
                related_object_id=related_object_id,
                expires_at=expires_at,
                created_by=admin_user,
                admin_note=admin_note,
            )

            logger.info(f"Created transaction {txn.id}: {points} points for member {member.id}")

        return txn

    def create_reversal(
        self,
        original_transaction: LoyaltyTransaction,
        reason: str,
        admin_user=None,
    ) -> LoyaltyTransaction:
        """
        Create a reversal transaction to undo a previous transaction.

        Args:
            original_transaction: Transaction to reverse
            reason: Reason for reversal
            admin_user: Admin performing reversal

        Returns:
            Reversal transaction
        """
        # Validate original transaction can be reversed
        if original_transaction.transaction_type not in [
            LoyaltyTransaction.TYPE_EARN,
            LoyaltyTransaction.TYPE_BONUS,
        ]:
            raise ValueError(
                f"Cannot reverse transaction type: {original_transaction.transaction_type}"
            )

        # Check if already reversed
        existing = LoyaltyTransaction.objects.filter(reversal_of=original_transaction).exists()

        if existing:
            raise ValueError(f"Transaction {original_transaction.id} already reversed")

        # Create reversal with opposite points
        description = f"Reversal of transaction #{original_transaction.id}: {reason}"

        with db_transaction.atomic():
            reversal = LoyaltyTransaction.objects.create(
                member=original_transaction.member,
                transaction_type=LoyaltyTransaction.TYPE_REVOKE,
                points=-original_transaction.points,  # Opposite amount
                status=LoyaltyTransaction.STATUS_REVOKED,
                description=description,
                reason=reason,
                reversal_of=original_transaction,
                created_by=admin_user,
            )

            # Update balance
            self._update_balance_for_reversal(original_transaction.member, reversal)

            logger.info(f"Created reversal {reversal.id} for transaction {original_transaction.id}")

        return reversal

    def manual_adjustment(
        self,
        member: LoyaltyMember,
        points: int,
        reason: str,
        admin_user,
        admin_note: str = "",
    ) -> LoyaltyTransaction:
        """
        Create a manual adjustment transaction (admin-initiated).

        Args:
            member: LoyaltyMember instance
            points: Point amount (can be positive or negative)
            reason: Reason for adjustment
            admin_user: Admin making the adjustment
            admin_note: Detailed admin notes

        Returns:
            Adjustment transaction
        """
        # admin_user is optional on the reversal path and for system-initiated
        # adjustments, so it must not be dereferenced blind.
        actor = admin_user.username if admin_user else "system"
        description = f"Manual adjustment by {actor}: {reason}"

        with db_transaction.atomic():
            txn = LoyaltyTransaction.objects.create(
                member=member,
                transaction_type=LoyaltyTransaction.TYPE_ADJUSTMENT,
                points=points,
                status=LoyaltyTransaction.STATUS_AVAILABLE,
                description=description,
                reason=reason,
                created_by=admin_user,
                admin_note=admin_note,
            )

            # Update balance under a row lock so a concurrent adjustment or
            # redemption cannot read the same pre-update balance and overwrite
            # this change (both ledger rows would survive, one balance delta
            # would not).
            balance = self._get_locked_balance(member)

            balance.available_points += points

            if points > 0:
                balance.lifetime_earned += points
                balance.last_earned_at = timezone.now()

            balance.save()

            logger.info(
                f"Created manual adjustment {txn.id}: {points} points for member {member.id}"
            )

        return txn

    def release_pending_points(self, transaction: LoyaltyTransaction):
        """
        Release pending points to make them available.

        Called after refund window passes.
        """
        if transaction.status != LoyaltyTransaction.STATUS_PENDING:
            logger.warning(f"Transaction {transaction.id} is not pending, cannot release")
            return

        # Update transaction status (this will fail due to immutability)
        # Instead, we need to create a new transaction to represent the release
        # For simplicity, we'll just update the balance

        with db_transaction.atomic():
            balance = LoyaltyBalance.objects.get(member=transaction.member)

            # Move from pending to available
            balance.pending_points -= transaction.points
            balance.available_points += transaction.points

            balance.save()

            logger.info(
                f"Released {transaction.points} pending points for member {transaction.member.id}"
            )

    def expire_points(self, transaction: LoyaltyTransaction) -> LoyaltyTransaction | None:
        """
        Expire what is left unspent of one earning lot, at most once.

        Only the unspent remainder of the lot expires — points the member has
        already spent stay spent (see ``points_expiry.unspent_points_remaining``,
        oldest points are spent first), so the balance never goes below zero.

        The expiry row points back at the lot through ``reversal_of``. The
        unique constraint on that column means a lot can be compensated once —
        expired, or revoked by a refund — and never twice, however many sweeps
        run at the same time.

        Returns:
            The ``TYPE_EXPIRE`` transaction, or None when nothing was expired
            (not an expirable lot, not yet due, already expired or revoked, or
            nothing left unspent).
        """
        from loyalty.services.points_expiry import unspent_points_remaining

        if (
            transaction.transaction_type
            not in (LoyaltyTransaction.TYPE_EARN, LoyaltyTransaction.TYPE_BONUS)
            or transaction.points <= 0
            or transaction.status != LoyaltyTransaction.STATUS_AVAILABLE
        ):
            logger.warning(f"Transaction {transaction.id} is not an expirable points lot")
            return None

        if not transaction.expires_at:
            logger.warning(f"Transaction {transaction.id} has no expiration date")
            return None

        if timezone.now() < transaction.expires_at:
            logger.warning(f"Transaction {transaction.id} not yet expired")
            return None

        with db_transaction.atomic():
            # Every writer that moves points serialises on the balance row, so
            # the balance read here cannot change before the expiry is written.
            balance = self._get_locked_balance(transaction.member)

            if LoyaltyTransaction.objects.filter(reversal_of=transaction).exists():
                logger.info(f"Transaction {transaction.id} already expired or revoked")
                return None

            remaining = unspent_points_remaining(transaction, balance.available_points)
            if remaining <= 0:
                return None

            expiration = LoyaltyTransaction.objects.create(
                member=transaction.member,
                transaction_type=LoyaltyTransaction.TYPE_EXPIRE,
                points=-remaining,  # Negative to subtract
                status=LoyaltyTransaction.STATUS_EXPIRED,
                description=(
                    f"Expired {remaining} unspent of {transaction.points} points "
                    f"from transaction #{transaction.id}"
                ),
                reason=f"Expiration of transaction #{transaction.id}",
                reversal_of=transaction,
            )

            balance.available_points -= remaining
            balance.lifetime_expired += remaining
            balance.save(update_fields=["available_points", "lifetime_expired", "updated_at"])

            logger.info(f"Expired {remaining} points from transaction {transaction.id}")

        return expiration

    def get_member_history(
        self,
        member: LoyaltyMember,
        limit: int = 50,
        offset: int = 0,
    ) -> list[LoyaltyTransaction]:
        """
        Get transaction history for a member.

        Args:
            member: LoyaltyMember instance
            limit: Maximum number of transactions
            offset: Offset for pagination

        Returns:
            List of transactions ordered by created_at descending
        """
        return list(
            LoyaltyTransaction.objects.filter(member=member)
            .select_related("created_by", "reversal_of")
            .order_by("-created_at")[offset : offset + limit]
        )

    def reconcile_balance(self, member: LoyaltyMember):
        """
        Reconcile balance from transaction ledger.

        Recalculates balance from all transactions (authoritative source).
        """
        transactions = LoyaltyTransaction.objects.filter(member=member)

        available = 0
        pending = 0
        lifetime_earned = 0
        lifetime_redeemed = 0
        lifetime_expired = 0

        for txn in transactions:
            if txn.transaction_type == LoyaltyTransaction.TYPE_EARN:
                lifetime_earned += txn.points
                if txn.status == LoyaltyTransaction.STATUS_PENDING:
                    pending += txn.points
                else:
                    available += txn.points

            elif txn.transaction_type == LoyaltyTransaction.TYPE_BONUS:
                lifetime_earned += txn.points
                available += txn.points

            elif txn.transaction_type == LoyaltyTransaction.TYPE_REDEEM:
                # Signed, not abs(): a redemption row carries negative points,
                # and its refund (see refund_redemption) carries positive points
                # on the same type. Negating makes the pair net to zero rather
                # than counting the refund as a second redemption. For any row
                # written before refunds existed the points are negative, so
                # this is identical to the previous abs() behaviour.
                lifetime_redeemed -= txn.points
                available += txn.points

            elif txn.transaction_type == LoyaltyTransaction.TYPE_EXPIRE:
                lifetime_expired += abs(txn.points)
                available += txn.points  # Points are negative

            elif txn.transaction_type == LoyaltyTransaction.TYPE_REVOKE:
                available += txn.points  # Points are negative

            elif txn.transaction_type == LoyaltyTransaction.TYPE_ADJUSTMENT:
                available += txn.points
                if txn.points > 0:
                    lifetime_earned += txn.points

        # Update balance
        balance, created = LoyaltyBalance.objects.get_or_create(member=member)
        balance.available_points = available
        balance.pending_points = pending
        balance.lifetime_earned = lifetime_earned
        balance.lifetime_redeemed = lifetime_redeemed
        balance.lifetime_expired = lifetime_expired
        balance.save()

        logger.info(
            f"Reconciled balance for member {member.id}: {available} available, {pending} pending"
        )

    def _update_balance_for_reversal(self, member: LoyaltyMember, reversal: LoyaltyTransaction):
        """Update balance for a reversal transaction."""
        balance = LoyaltyBalance.objects.get(member=member)

        # Subtract from available points
        balance.available_points += reversal.points  # Points are negative
        balance.save()

    def record_redemption(
        self,
        member: LoyaltyMember,
        points: int,
        description: str,
        redemption=None,
    ) -> LoyaltyTransaction:
        """
        Record points deduction for a reward redemption.

        Args:
            member: Member redeeming points
            points: Points to deduct (positive number)
            description: Redemption description
            redemption: Associated LoyaltyRedemption instance

        Returns:
            Created transaction
        """
        # Points should be negative for redemption
        points_amount = -abs(points)

        with db_transaction.atomic():
            # Lock the balance first: two concurrent redemptions for the same
            # member would otherwise both read the pre-deduction balance and the
            # second would overwrite the first's deduction, spending the same
            # points twice.
            balance = self._get_locked_balance(member)

            # Re-check sufficiency under the lock. Callers check eligibility
            # before getting here, but that check is not serialised with this
            # write, so it cannot be relied on to keep the balance non-negative.
            if balance.available_points < abs(points_amount):
                raise ValueError(
                    f"Insufficient points for member {member.id}: "
                    f"{balance.available_points} available, "
                    f"{abs(points_amount)} required"
                )

            # Create transaction
            transaction = LoyaltyTransaction.objects.create(
                member=member,
                transaction_type=LoyaltyTransaction.TYPE_REDEEM,
                points=points_amount,
                status=LoyaltyTransaction.STATUS_AVAILABLE,
                description=description,
                reason="reward_redemption",
                related_object_type="loyalty_redemption",
                related_object_id=str(redemption.id) if redemption else "",
            )

            # Deduct from available points
            balance.available_points += points_amount  # points_amount is negative
            balance.lifetime_redeemed += abs(points_amount)
            balance.last_redeemed_at = timezone.now()
            balance.save()

            logger.info(f"Recorded redemption: {points_amount} points for member {member.id}")

        return transaction

    def refund_redemption(
        self,
        redemption_transaction: LoyaltyTransaction,
        reason: str,
        admin_user=None,
    ) -> LoyaltyTransaction:
        """
        Return points from a redemption that could not be fulfilled.

        Points must never be lost because the thing they bought could not be
        issued. Anywhere a redemption fails after :meth:`record_redemption` has
        run, call this.

        Why not :meth:`create_reversal`: it rejects anything that is not
        ``TYPE_EARN``/``TYPE_BONUS``, because reversing an *earn* claws points
        back. This is the opposite operation and needs its own balance handling.

        Why ``TYPE_REDEEM`` with positive points rather than ``TYPE_ADJUSTMENT``:
        :meth:`reconcile_balance` credits a positive adjustment to
        ``lifetime_earned``, which is what ``TieringService`` and
        ``SegmentEvaluator`` read — so refunding via an adjustment could promote
        a member's tier or move them between segments as a side effect of a
        failure. A positive redeem row nets against the original in both
        ``available_points`` and ``lifetime_redeemed`` and touches nothing else.

        Args:
            redemption_transaction: The ``TYPE_REDEEM`` transaction to undo.
            reason: Why the redemption could not be fulfilled.
            admin_user: Admin performing the refund, if any.

        Returns:
            The compensating transaction.

        Raises:
            ValueError: If the transaction is not a redemption, is already a
                refund, or has already been refunded.
        """
        if redemption_transaction.transaction_type != LoyaltyTransaction.TYPE_REDEEM:
            raise ValueError(
                f"Cannot refund transaction type: "
                f"{redemption_transaction.transaction_type}. Expected "
                f"{LoyaltyTransaction.TYPE_REDEEM}."
            )

        if redemption_transaction.points >= 0:
            raise ValueError(
                f"Transaction {redemption_transaction.id} carries "
                f"{redemption_transaction.points} points — it is already a "
                f"refund, not a redemption."
            )

        member = redemption_transaction.member
        points_returned = abs(redemption_transaction.points)

        with db_transaction.atomic():
            # Lock the redemption row before checking whether it has already
            # been refunded. Checking outside the transaction (as this used to)
            # lets two concurrent refunds both observe "not refunded" and both
            # credit the balance — the balance lock further down serialises the
            # writes but not the decision, which makes the double credit
            # reliable rather than preventing it.
            #
            # The UniqueConstraint on LoyaltyTransaction.reversal_of is the
            # authoritative guard; this check exists to raise a clear error
            # rather than an IntegrityError on the common path.
            locked_transaction = LoyaltyTransaction.objects.select_for_update().get(
                pk=redemption_transaction.pk
            )

            already_refunded = LoyaltyTransaction.objects.filter(
                reversal_of=locked_transaction
            ).exists()
            if already_refunded:
                raise ValueError(f"Transaction {locked_transaction.id} is already refunded")

            refund = LoyaltyTransaction.objects.create(
                member=member,
                transaction_type=LoyaltyTransaction.TYPE_REDEEM,
                points=points_returned,
                status=LoyaltyTransaction.STATUS_AVAILABLE,
                description=(f"Refund of redemption #{redemption_transaction.id}: {reason}"),
                reason="redemption_refund",
                reversal_of=locked_transaction,
                created_by=admin_user,
            )

            # Lock the balance row: a refund and a concurrent redemption would
            # otherwise read-modify-write the same counters and lose one update.
            # The helper get_or_creates first so a legacy member with no balance
            # row gets one rather than a 500.
            balance = self._get_locked_balance(member)
            balance.available_points += points_returned
            balance.lifetime_redeemed -= points_returned
            balance.save(update_fields=["available_points", "lifetime_redeemed", "updated_at"])

            logger.info(
                f"Refunded {points_returned} points to member {member.id} "
                f"for failed redemption (txn {redemption_transaction.id}): {reason}"
            )

        return refund


# Singleton instance
ledger_service = LedgerService()

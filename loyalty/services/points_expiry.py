"""
Loyalty points expiry.

Points are earned in lots (one ``TYPE_EARN`` / ``TYPE_BONUS`` transaction each,
with its own ``expires_at``) but spent from one pooled balance. When a lot
expires, only the part of it the member has not spent is taken: spending uses
the oldest points first, so what is left of a lot is whatever the balance holds
beyond the points that arrived after it, capped at the lot and never below zero.

The scheduled sweep only expires lots whose expiry date falls after the moment
the store upgraded (``loyalty.services.expiry_enforcement``). Older lots are the
backlog: ``manage.py expiry_backlog`` lists them, and only ``--apply`` expires
them.
"""

import logging
from datetime import timedelta

from django.db.models import Q
from django.utils import timezone

from loyalty.models import LoyaltyBalance, LoyaltyTransaction

logger = logging.getLogger(__name__)

EXPIRABLE_TYPES = (LoyaltyTransaction.TYPE_EARN, LoyaltyTransaction.TYPE_BONUS)

# Positive rows that add points to the balance. A pending earn counts too: its
# points are not spendable yet, so counting them can only make the unspent part
# of an older lot smaller, never larger.
_INFLOW_TYPES = (
    LoyaltyTransaction.TYPE_EARN,
    LoyaltyTransaction.TYPE_BONUS,
    LoyaltyTransaction.TYPE_ADJUSTMENT,
    LoyaltyTransaction.TYPE_REDEEM,  # a refunded redemption gives points back
)


def unspent_points_remaining(lot, available_points):
    """
    Work out how many of an earning lot's points are still unspent, spending the oldest points first.

    ``available_points`` is the member's current spendable balance. The answer
    is::

        min(lot points, max(0, available - points added since the lot))

    where "points added since" counts later earns, bonuses, increase
    adjustments and redemption refunds, less whatever of them has since been
    revoked or expired. Redemptions, decreases and the expiry or revoke of
    older lots are already reflected in the balance. A lot that has itself been
    revoked or expired has nothing left.

    Read-only; ``LedgerService.expire_points`` calls it under the balance lock.
    """
    if lot.points <= 0:
        return 0
    if LoyaltyTransaction.objects.filter(reversal_of=lot).exists():
        return 0

    later_rows = (
        LoyaltyTransaction.objects.filter(member_id=lot.member_id)
        .filter(Q(created_at__gt=lot.created_at) | Q(created_at=lot.created_at, pk__gt=lot.pk))
        .values_list("pk", "transaction_type", "points", "reversal_of_id")
    )

    added = {}
    compensated = {}
    for pk, transaction_type, points, reversal_of_id in later_rows:
        if points > 0 and transaction_type in _INFLOW_TYPES:
            added[pk] = points
        if points < 0 and reversal_of_id is not None:
            compensated[reversal_of_id] = compensated.get(reversal_of_id, 0) - points

    added_since = sum(max(points - compensated.get(pk, 0), 0) for pk, points in added.items())
    return max(0, min(lot.points, available_points - added_since))


def _available_points(member_id):
    """Return the member's cached spendable balance (0 if they have no balance row)."""
    balance = LoyaltyBalance.objects.filter(member_id=member_id).only("available_points").first()
    return balance.available_points if balance else 0


def _expirable_lots():
    """Earning lots that can expire: available, positive, dated, not yet expired or revoked."""
    return LoyaltyTransaction.objects.filter(
        transaction_type__in=EXPIRABLE_TYPES,
        status=LoyaltyTransaction.STATUS_AVAILABLE,
        points__gt=0,
        expires_at__isnull=False,
        reversals__isnull=True,
    )


def expire_lot_points(lot, include_backlog=False):
    """
    Expire the unspent part of one earning lot once it is due.

    A lot whose expiry date fell on or before the upgrade is the backlog and is
    left alone unless ``include_backlog`` is set (``expiry_backlog --apply``).

    Returns the ``TYPE_EXPIRE`` transaction, or None when nothing was expired.
    """
    from loyalty.services.expiry_enforcement import LOYALTY_POINTS, is_backlog
    from loyalty.services.ledger_service import ledger_service

    if not include_backlog and is_backlog(LOYALTY_POINTS, lot.expires_at):
        return None
    return ledger_service.expire_points(lot)


def expire_due_loyalty_points():
    """
    Expire the unspent part of every earning lot whose expiry date has passed since the upgrade.

    Each lot is its own transaction, so one failure is logged and the others
    carry on. The sweep remembers how far it got: a lot is looked at once
    after its expiry date (a fully spent lot stays fully spent), and the mark
    is held back before any lot that failed so the next run retries it.

    Returns:
        dict: ``expired_lots``, ``points_expired`` and ``failed`` counts.
    """
    from loyalty.services.expiry_enforcement import (
        LOYALTY_POINTS,
        get_expiry_enforcement,
        record_sweep_progress,
    )

    record = get_expiry_enforcement(LOYALTY_POINTS)
    now = timezone.now()
    mark = max(record.enforced_from, record.processed_through or record.enforced_from)

    due = (
        _expirable_lots()
        .filter(expires_at__gt=record.enforced_from, expires_at__lte=now)
        .filter(Q(expires_at__gt=mark) | Q(created_at__gt=mark))
        .select_related("member")
        .order_by("expires_at", "pk")
    )

    expired_lots = points_expired = failed = 0
    earliest_failure = None
    for lot in list(due):
        try:
            row = expire_lot_points(lot)
        except Exception:
            failed += 1
            logger.exception(f"Could not expire points lot {lot.id}; will retry next run")
            if earliest_failure is None or lot.expires_at < earliest_failure:
                earliest_failure = lot.expires_at
            continue
        if row is not None:
            expired_lots += 1
            points_expired += -row.points

    progress = now
    if earliest_failure is not None:
        progress = max(mark, earliest_failure - timedelta(microseconds=1))
    record_sweep_progress(LOYALTY_POINTS, progress)

    return {"expired_lots": expired_lots, "points_expired": points_expired, "failed": failed}


def find_loyalty_points_backlog():
    """
    List points whose expiry date fell on or before the upgrade and are still unspent.

    Read-only. Returns dicts with ``lot``, ``member``, ``customer`` and
    ``unspent`` points, oldest expiry first. The numbers are a snapshot;
    applying the backlog recomputes each lot under the balance lock.
    """
    from loyalty.services.expiry_enforcement import LOYALTY_POINTS, expiry_enforced_from

    lots = (
        _expirable_lots()
        .filter(expires_at__lte=expiry_enforced_from(LOYALTY_POINTS))
        .select_related("member", "member__customer")
        .order_by("expires_at", "pk")
    )

    available_by_member = {}
    backlog = []
    for lot in lots:
        if lot.member_id not in available_by_member:
            available_by_member[lot.member_id] = _available_points(lot.member_id)
        unspent = unspent_points_remaining(lot, available_by_member[lot.member_id])
        if unspent > 0:
            backlog.append(
                {
                    "lot": lot,
                    "member": lot.member,
                    "customer": lot.member.customer,
                    "unspent": unspent,
                }
            )
    return backlog


def expire_loyalty_points_backlog():
    """
    Expire the unspent points whose expiry date fell on or before the upgrade.

    Only ever run on the merchant's explicit instruction (``expiry_backlog
    --apply``). Each lot is its own transaction; a failure is logged and
    counted, and the rest carry on.

    Returns:
        dict: ``expired_lots``, ``points_expired`` and ``failed`` counts.
    """
    expired_lots = points_expired = failed = 0
    for entry in find_loyalty_points_backlog():
        lot = entry["lot"]
        try:
            row = expire_lot_points(lot, include_backlog=True)
        except Exception:
            failed += 1
            logger.exception(f"Could not expire backlog points lot {lot.id}")
            continue
        if row is not None:
            expired_lots += 1
            points_expired += -row.points
    return {"expired_lots": expired_lots, "points_expired": points_expired, "failed": failed}


def expiring_points_for_member(member, within_days=30):
    """
    Count the member's points that will expire within the window if they spend nothing more.

    Uses the same oldest-first rule as expiry itself, so points already spent
    are not counted as "expiring".
    """
    now = timezone.now()
    lots = _expirable_lots().filter(
        member=member,
        expires_at__gt=now,
        expires_at__lte=now + timedelta(days=within_days),
    )
    available = _available_points(member.pk)
    return sum(unspent_points_remaining(lot, available) for lot in lots)


def unspent_points_to_remind(lot, available_points=None):
    """
    Return how many of an earning lot's points a reminder may mention, or 0 for no reminder.

    A lot gets no reminder when it is spent, revoked or already expired, or when
    its expiry date fell on or before the upgrade (it will not expire by itself).
    """
    from loyalty.services.expiry_enforcement import LOYALTY_POINTS, is_backlog

    if is_backlog(LOYALTY_POINTS, lot.expires_at):
        return 0
    if not _expirable_lots().filter(pk=lot.pk).exists():
        return 0
    if available_points is None:
        available_points = _available_points(lot.member_id)
    return unspent_points_remaining(lot, available_points)

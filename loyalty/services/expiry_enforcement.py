"""
When automatic expiry of points and store credit started on this store.

Expiry was never enforced before 1.9.2, so an install upgrading from an older
version may hold years of balances whose expiry date has long passed. Expiring
all of that on the first nightly run would wipe customers' balances without
warning. The rule instead:

* the scheduled sweep only expires balances whose expiry date falls AFTER the
  moment the store upgraded (``enforced_from``);
* older ones are the backlog, listed by ``manage.py expiry_backlog`` and expired
  only when the merchant runs that command with ``--apply``.
"""

from django.utils import timezone

from loyalty.models import ExpiryEnforcement

LOYALTY_POINTS = ExpiryEnforcement.KIND_LOYALTY_POINTS
REFERRAL_CREDIT = ExpiryEnforcement.KIND_REFERRAL_CREDIT


def get_expiry_enforcement(kind):
    """Return the enforcement record for a balance type, starting it now if none exists.

    The upgrade migration creates both records. If one is missing anyway (a
    restored database, a deleted row) it is created with ``enforced_from`` set
    to now, so a missing record can only ever delay expiry, never make it
    retroactive.
    """
    record, _created = ExpiryEnforcement.objects.get_or_create(
        kind=kind, defaults={"enforced_from": timezone.now()}
    )
    return record


def expiry_enforced_from(kind):
    """Return the moment after which expiry dates of this balance type are enforced automatically."""
    return get_expiry_enforcement(kind).enforced_from


def is_backlog(kind, expires_at):
    """True if an expiry date fell on or before the upgrade, so only the merchant may apply it."""
    return expires_at is not None and expires_at <= expiry_enforced_from(kind)


def record_sweep_progress(kind, processed_through):
    """Record how far the scheduled sweep has handled expiry dates for this balance type."""
    ExpiryEnforcement.objects.filter(kind=kind).update(
        processed_through=processed_through, updated_at=timezone.now()
    )

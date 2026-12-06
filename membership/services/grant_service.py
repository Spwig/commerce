"""
Grant lifecycle service.

Owns every transition of a :class:`~membership.models.Membership` through its
``free → pending → active → expired | cancelled`` lifecycle. All transitions are
atomic and audited, and are *additive*: a tier change moves a grant forward to
``active`` and never routes it through a revoked state where pricing would be
wrong.
"""

import logging

from django.db import transaction
from django.utils import timezone

from membership.models import Membership

logger = logging.getLogger(__name__)


class GrantService:
    """Create and transition membership grants.

    The one place membership status changes, so the lifecycle stays auditable
    and the "derive, never denormalize" rule holds — callers mutate grants only
    through these methods.
    """

    @classmethod
    def _audit(cls, *, user, action, membership, old_status, request=None):
        """Record a grant transition in the admin audit log, after the grant commits.

        Scheduled with ``on_commit`` so a failing audit insert can neither poison
        nor roll back the enclosing grant transaction (a DB error inside the
        atomic block would otherwise mark it for rollback even though
        ``AuditService.log`` swallows the exception), and so a rolled-back grant
        is never logged as if it happened. Values are captured now; the write
        runs once the transition is durable.
        """
        resource_id = membership.pk
        new_value = {"status": membership.status, "tier_id": membership.tier_id}

        def _write():
            try:
                from admin_api.services.audit_service import AuditService

                AuditService.log(
                    user=user,
                    action=f"membership.{action}",
                    resource_type="membership",
                    resource_id=resource_id,
                    old_value={"status": old_status},
                    new_value=new_value,
                    request=request,
                )
            except Exception:  # pragma: no cover - auditing must never break a grant
                logger.exception("Failed to audit membership.%s for grant %s", action, resource_id)

        transaction.on_commit(_write)

    @classmethod
    @transaction.atomic
    def convert_customer(
        cls,
        customer,
        tier,
        *,
        source=Membership.SOURCE_ADMIN,
        actor=None,
        require_approval=False,
        expires_at=None,
        subscription=None,
        invited_by=None,
        request=None,
    ):
        """Grant or upgrade a customer's membership to ``tier``.

        Creates the grant if absent, then moves it forward to ``active`` (or
        ``pending`` when approval/payment is still required). Never transits a
        revoked state, so an existing member's price stays correct throughout.
        """
        membership, _created = Membership.objects.select_for_update().get_or_create(
            customer=customer,
            defaults={"tier": tier, "source": source},
        )
        old_status = membership.status
        membership.tier = tier
        membership.source = source
        if subscription is not None:
            membership.subscription = subscription
        if invited_by is not None:
            membership.invited_by = invited_by

        # Set the grant's terms (incl. expiry) regardless of branch, so a
        # time-limited grant created as 'pending' keeps its deadline through a
        # later activate() instead of silently becoming perpetual.
        membership.expires_at = expires_at
        if require_approval:
            membership.status = Membership.STATUS_PENDING
        else:
            membership.status = Membership.STATUS_ACTIVE
            membership.activated_at = membership.activated_at or timezone.now()
            membership.cancelled_at = None
        membership.save()

        cls._audit(
            user=actor,
            action="convert",
            membership=membership,
            old_status=old_status,
            request=request,
        )
        return membership

    @classmethod
    @transaction.atomic
    def activate(cls, membership, *, actor=None, expires_at=None, request=None):
        """Activate a pending/free grant. Idempotent for already-active grants."""
        membership = Membership.objects.select_for_update().get(pk=membership.pk)
        old_status = membership.status
        membership.status = Membership.STATUS_ACTIVE
        membership.activated_at = membership.activated_at or timezone.now()
        membership.cancelled_at = None
        if expires_at is not None:
            membership.expires_at = expires_at
        membership.save()
        cls._audit(
            user=actor,
            action="activate",
            membership=membership,
            old_status=old_status,
            request=request,
        )
        return membership

    @classmethod
    @transaction.atomic
    def cancel(cls, membership, *, actor=None, request=None):
        """Cancel a grant (merchant or customer initiated)."""
        membership = Membership.objects.select_for_update().get(pk=membership.pk)
        old_status = membership.status
        membership.status = Membership.STATUS_CANCELLED
        membership.cancelled_at = timezone.now()
        membership.save()
        cls._audit(
            user=actor,
            action="cancel",
            membership=membership,
            old_status=old_status,
            request=request,
        )
        return membership

    @classmethod
    @transaction.atomic
    def expire(cls, membership, *, actor=None, only_if_lapsed=False, request=None):
        """Expire a grant.

        With ``only_if_lapsed`` (used by the nightly sweep) the lapsed predicate
        is re-checked while holding the row lock, so a grant renewed between the
        sweep's selection and the lock is left untouched instead of being wrongly
        expired. Without it, the transition is unconditional (admin force-expire).
        """
        membership = Membership.objects.select_for_update().get(pk=membership.pk)
        if only_if_lapsed:
            now = timezone.now()
            still_lapsed = (
                membership.status == Membership.STATUS_ACTIVE
                and membership.expires_at is not None
                and membership.expires_at <= now
            )
            if not still_lapsed:
                return membership
        old_status = membership.status
        membership.status = Membership.STATUS_EXPIRED
        membership.save()
        cls._audit(
            user=actor,
            action="expire",
            membership=membership,
            old_status=old_status,
            request=request,
        )
        return membership

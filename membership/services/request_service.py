"""
Membership request service.

The self-serve "request access" flow and the admin approval queue. Approve and
reject are guarded transitions taken under a row lock, so two reviewers can't
double-process one request; approval grants the tier and both outcomes notify
the customer.
"""

import logging

from django.db import transaction
from django.utils import timezone

from membership.models import Membership, MembershipRequest
from membership.services.grant_service import GrantService

logger = logging.getLogger(__name__)


class RequestService:
    """Submit, approve, and reject membership requests."""

    @classmethod
    @transaction.atomic
    def submit_request(cls, customer, tier, *, note="", request=None):
        """File (or return the existing) pending request for ``customer`` + ``tier``.

        Idempotent per customer+tier while pending (enforced by a partial unique
        constraint), so a double-submit returns the existing request.
        """
        existing = MembershipRequest.objects.filter(
            customer=customer, tier=tier, status=MembershipRequest.STATUS_PENDING
        ).first()
        if existing is not None:
            return existing
        return MembershipRequest.objects.create(customer=customer, tier=tier, note=note)

    @classmethod
    @transaction.atomic
    def approve(cls, request_obj, staff, *, review_note="", request=None):
        """Approve a pending request under lock and grant the tier. No-op if not pending."""
        req = (
            MembershipRequest.objects.select_for_update()
            .select_related("tier", "customer")
            .get(pk=request_obj.pk)
        )
        if req.status != MembershipRequest.STATUS_PENDING:
            return req  # already decided — the other reviewer won

        req.status = MembershipRequest.STATUS_APPROVED
        req.reviewed_by = staff
        req.reviewed_at = timezone.now()
        req.review_note = review_note
        req.save(
            update_fields=["status", "reviewed_by", "reviewed_at", "review_note", "updated_at"]
        )

        GrantService.convert_customer(
            req.customer,
            req.tier,
            source=Membership.SOURCE_SELF_SERVE,
            actor=staff,
            request=request,
        )
        cls._notify(req, "membership_request_approved")
        cls._audit(staff, "request.approve", req, request)
        return req

    @classmethod
    @transaction.atomic
    def reject(cls, request_obj, staff, *, review_note="", request=None):
        """Reject a pending request under lock. No-op if not pending."""
        req = (
            MembershipRequest.objects.select_for_update()
            .select_related("tier", "customer")
            .get(pk=request_obj.pk)
        )
        if req.status != MembershipRequest.STATUS_PENDING:
            return req

        req.status = MembershipRequest.STATUS_REJECTED
        req.reviewed_by = staff
        req.reviewed_at = timezone.now()
        req.review_note = review_note
        req.save(
            update_fields=["status", "reviewed_by", "reviewed_at", "review_note", "updated_at"]
        )

        cls._notify(req, "membership_request_rejected")
        cls._audit(staff, "request.reject", req, request)
        return req

    @staticmethod
    def _notify(req, template_type):
        try:
            from core.models import SiteSettings
            from email_system.services.email_sender import EmailSendingService

            email = getattr(req.customer, "email", "")
            if not email:
                return
            settings_obj = SiteSettings.get_settings()
            EmailSendingService.send_template_email(
                to_email=email,
                template_type=template_type,
                context={
                    "first_name": req.customer.get_full_name() or req.customer.get_username(),
                    "store_name": getattr(settings_obj, "site_name", "") or "the store",
                    "tier_name": req.tier.name,
                    "review_note": req.review_note or "",
                },
            )
        except Exception:  # pragma: no cover - notification must never break a decision
            logger.exception("Failed to send %s for request %s", template_type, req.pk)

    @staticmethod
    def _audit(user, action, req, request=None):
        try:
            from admin_api.services.audit_service import AuditService

            AuditService.log(
                user=user,
                action=f"membership.{action}",
                resource_type="membership_request",
                resource_id=req.pk,
                new_value={"status": req.status, "tier_id": req.tier_id},
                request=request,
            )
        except Exception:  # pragma: no cover
            logger.exception("Failed to audit %s for request %s", action, req.pk)

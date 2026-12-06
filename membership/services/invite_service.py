"""
Membership invitation service.

Admins can invite anyone into a tier; members can invite others when their tier
grants an invite quota. Invitations are signed, single-use, expiring tokens
delivered by email. Accepting grants the tier — or, when the tier requires
approval for member-sourced joins, files a request for an admin to review.
"""

import logging
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from membership.models import Membership, MembershipInvitation
from membership.services.grant_service import GrantService

logger = logging.getLogger(__name__)

DEFAULT_INVITE_TTL_DAYS = 14


class InviteService:
    """Create, send, and accept membership invitations."""

    @staticmethod
    def _accept_url(token):
        from core.models import SiteSettings

        settings_obj = SiteSettings.get_settings()
        site_url = (getattr(settings_obj, "site_url", "") or "").rstrip("/")
        return f"{site_url}/en/account/membership/accept/{token}/"

    @classmethod
    def send_invite_email(cls, invitation, inviter_name):
        """Render + queue the invitation email. Returns the outbox (or None on failure)."""
        from core.models import SiteSettings
        from email_system.services.email_sender import EmailSendingService

        settings_obj = SiteSettings.get_settings()
        context = {
            "first_name": invitation.first_name or "",
            "store_name": getattr(settings_obj, "site_name", "") or "the store",
            "tier_name": invitation.tier.name,
            "invited_by": inviter_name,
            "accept_url": cls._accept_url(invitation.token),
            "expires_at": invitation.expires_at,
        }
        return EmailSendingService.send_template_email(
            to_email=invitation.email,
            template_type="membership_invitation",
            context=context,
        )

    @classmethod
    @transaction.atomic
    def create_admin_invite(
        cls,
        tier,
        email,
        *,
        invited_by=None,
        first_name="",
        last_name="",
        ttl_days=DEFAULT_INVITE_TTL_DAYS,
        request=None,
    ):
        """Admin-initiated invitation into ``tier``.

        Creates the invitation and sends the email; if the email can't be queued
        the invitation is rolled back (an undeliverable token is useless).
        """
        invitation = MembershipInvitation.objects.create(
            email=email,
            first_name=first_name,
            last_name=last_name,
            tier=tier,
            invited_by=invited_by,
            invite_source=MembershipInvitation.SOURCE_ADMIN,
            token=MembershipInvitation.generate_token(),
            expires_at=timezone.now() + timedelta(days=ttl_days),
        )
        inviter_name = (
            (invited_by.get_full_name() or invited_by.get_username()) if invited_by else "an admin"
        )
        outbox = cls.send_invite_email(invitation, inviter_name)
        if outbox is None or getattr(outbox, "status", None) == "skipped":
            raise RuntimeError("Could not queue the invitation email.")
        cls.audit_invite(request and request.user, "invite.create_admin", invitation, request)
        return invitation

    @classmethod
    def member_invite_quota_remaining(cls, member_user, tier):
        """How many more invites this member may send for ``tier`` (0 if disabled)."""
        quota = tier.member_invite_quota or 0
        if quota <= 0:
            return 0
        outstanding = MembershipInvitation.objects.filter(
            invited_by=member_user,
            tier=tier,
            invite_source=MembershipInvitation.SOURCE_MEMBER,
            is_accepted=False,
            expires_at__gt=timezone.now(),
        ).count()
        return max(0, quota - outstanding)

    @classmethod
    @transaction.atomic
    def create_member_invite(cls, member_user, email, *, first_name="", last_name="", request=None):
        """Member-initiated invitation. Enforces the tier's per-member invite quota."""
        membership = Membership.objects.filter(customer=member_user).select_related("tier").first()
        if membership is None or not membership.is_active_member or membership.tier is None:
            raise PermissionError("Only an active member can invite others.")
        tier = membership.tier
        if cls.member_invite_quota_remaining(member_user, tier) <= 0:
            raise PermissionError("You have no invitations left to send.")

        invitation = MembershipInvitation.objects.create(
            email=email,
            first_name=first_name,
            last_name=last_name,
            tier=tier,
            invited_by=member_user,
            invite_source=MembershipInvitation.SOURCE_MEMBER,
            token=MembershipInvitation.generate_token(),
            expires_at=timezone.now() + timedelta(days=DEFAULT_INVITE_TTL_DAYS),
        )
        inviter_name = member_user.get_full_name() or member_user.get_username()
        outbox = cls.send_invite_email(invitation, inviter_name)
        if outbox is None or getattr(outbox, "status", None) == "skipped":
            raise RuntimeError("Could not queue the invitation email.")
        cls.audit_invite(member_user, "invite.create_member", invitation, request)
        return invitation

    @classmethod
    @transaction.atomic
    def accept_invite(cls, token, user, *, request=None):
        """Accept an invitation as ``user``. Single-use and expiry are enforced under lock.

        Returns ("granted", Membership) when the tier is granted immediately, or
        ("pending", MembershipRequest) when the tier requires approval for a
        member-sourced invite.
        """
        from membership.services.request_service import RequestService

        invitation = (
            MembershipInvitation.objects.select_for_update()
            .select_related("tier")
            .filter(token=token)
            .first()
        )
        if invitation is None or not invitation.is_valid:
            raise ValueError("This invitation is no longer valid.")

        # Bind the invitation to the address it was sent to: a forwarded/leaked
        # link can't be claimed by a different account. Defence-in-depth — the
        # view checks this too for a friendlier message.
        user_email = (getattr(user, "email", "") or "").strip().lower()
        if user_email != invitation.email.strip().lower():
            raise PermissionError("This invitation was sent to a different email address.")

        # Don't silently downgrade an existing higher/equal-rank active member.
        current = Membership.objects.filter(customer=user).select_related("tier").first()
        if (
            current is not None
            and current.is_active_member
            and current.tier is not None
            and current.tier.rank >= invitation.tier.rank
        ):
            invitation.is_accepted = True
            invitation.accepted_at = timezone.now()
            invitation.save(update_fields=["is_accepted", "accepted_at"])
            cls.audit_invite(user, "invite.accept_noop", invitation, request)
            return ("granted", current)

        invitation.is_accepted = True
        invitation.accepted_at = timezone.now()
        invitation.save(update_fields=["is_accepted", "accepted_at"])

        tier = invitation.tier
        # An admin invite is itself the approval. A member-sourced invite into a
        # tier that gates joining (requires_approval) or that specifically gates
        # member invites still files a request for an admin to review.
        needs_approval = invitation.invite_source == MembershipInvitation.SOURCE_MEMBER and (
            tier.requires_approval or tier.member_invites_require_approval
        )
        if needs_approval:
            req = RequestService.submit_request(
                user, tier, note="Accepted a member invitation.", request=request
            )
            cls.audit_invite(user, "invite.accept_pending", invitation, request)
            return ("pending", req)

        membership = GrantService.convert_customer(
            user,
            tier,
            source=Membership.SOURCE_INVITE,
            invited_by=invitation.invited_by,
            actor=user,
            request=request,
        )
        cls.audit_invite(user, "invite.accept", invitation, request)
        return ("granted", membership)

    @staticmethod
    def audit_invite(user, action, invitation, request=None):
        try:
            from admin_api.services.audit_service import AuditService

            AuditService.log(
                user=user,
                action=f"membership.{action}",
                resource_type="membership_invitation",
                resource_id=invitation.pk,
                new_value={"tier_id": invitation.tier_id, "email": invitation.email},
                request=request,
            )
        except Exception:  # pragma: no cover - auditing must never break the flow
            logger.exception("Failed to audit %s for invitation %s", action, invitation.pk)

"""Phase 4: membership invitations, member-invite quota, and the request/approval queue."""

from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone

from membership.models import (
    Membership,
    MembershipInvitation,
    MembershipRequest,
    MembershipTier,
)
from membership.services import GrantService, InviteService, RequestService

User = get_user_model()


def _user(name):
    return User.objects.create_user(username=name, email=f"{name}@example.com")


def _invitation(tier, *, email="invitee@example.com", source="admin", invited_by=None, days=7):
    return MembershipInvitation.objects.create(
        email=email,
        tier=tier,
        invited_by=invited_by,
        invite_source=source,
        token=MembershipInvitation.generate_token(),
        expires_at=timezone.now() + timedelta(days=days),
    )


@pytest.fixture
def tier(db):
    return MembershipTier.objects.create(name="Club", slug="club")


# --- accept flow ----------------------------------------------------------


@pytest.mark.django_db
def test_accept_invite_grants_membership(tier):
    user = _user("a")
    inv = _invitation(tier, email=user.email)
    outcome, obj = InviteService.accept_invite(inv.token, user)
    assert outcome == "granted"
    assert obj.is_active_member and obj.tier_id == tier.id
    assert obj.source == Membership.SOURCE_INVITE
    inv.refresh_from_db()
    assert inv.is_accepted


@pytest.mark.django_db
def test_accept_rejects_a_different_email(tier):
    inv = _invitation(tier, email="invited@example.com")
    with pytest.raises(PermissionError):
        InviteService.accept_invite(inv.token, _user("someone_else"))


@pytest.mark.django_db
def test_accept_does_not_downgrade_existing_higher_tier(db):
    gold = MembershipTier.objects.create(name="Gold", slug="gold", rank=20)
    silver = MembershipTier.objects.create(name="Silver", slug="silver", rank=10)
    user = _user("a")
    GrantService.convert_customer(user, gold)
    inv = _invitation(silver, email=user.email)
    outcome, obj = InviteService.accept_invite(inv.token, user)
    assert outcome == "granted"
    assert obj.tier_id == gold.id  # kept the higher tier, not downgraded


@pytest.mark.django_db
def test_accept_is_single_use(tier):
    user_a = _user("a")
    inv = _invitation(tier, email=user_a.email)
    InviteService.accept_invite(inv.token, user_a)
    with pytest.raises(ValueError):
        InviteService.accept_invite(inv.token, _user("b"))


@pytest.mark.django_db
def test_accept_expired_invite_rejected(tier):
    inv = _invitation(tier, days=-1)
    with pytest.raises(ValueError):
        InviteService.accept_invite(inv.token, _user("a"))


@pytest.mark.django_db
def test_member_source_invite_into_approval_tier_files_request(db):
    tier = MembershipTier.objects.create(name="VIP", slug="vip", requires_approval=True)
    user = _user("a")
    inv = _invitation(tier, source="member", email=user.email)
    outcome, obj = InviteService.accept_invite(inv.token, user)
    assert outcome == "pending"
    assert isinstance(obj, MembershipRequest) and obj.status == MembershipRequest.STATUS_PENDING
    # Not yet an active member — awaiting approval.
    assert not Membership.objects.filter(customer=user, status=Membership.STATUS_ACTIVE).exists()


# --- member-invite quota --------------------------------------------------


@pytest.mark.django_db
def test_member_invite_quota_remaining(db):
    tier = MembershipTier.objects.create(name="Club", slug="club", member_invite_quota=2)
    member = _user("m")
    GrantService.convert_customer(member, tier)
    assert InviteService.member_invite_quota_remaining(member, tier) == 2
    _invitation(tier, source="member", invited_by=member)
    assert InviteService.member_invite_quota_remaining(member, tier) == 1


@pytest.mark.django_db
def test_create_member_invite_refused_when_not_a_member(tier):
    stranger = _user("s")
    with pytest.raises(PermissionError):
        InviteService.create_member_invite(stranger, "x@example.com")


@pytest.mark.django_db
def test_create_member_invite_refused_over_quota(db):
    tier = MembershipTier.objects.create(name="Club", slug="club", member_invite_quota=0)
    member = _user("m")
    GrantService.convert_customer(member, tier)
    with pytest.raises(PermissionError):
        InviteService.create_member_invite(member, "x@example.com")


@pytest.mark.django_db
def test_admin_invite_fails_closed_when_email_cannot_be_sent(tier, monkeypatch):
    """If the invitation email can't be queued, the undeliverable token must not persist."""
    monkeypatch.setattr(
        InviteService, "send_invite_email", classmethod(lambda cls, inv, name: None)
    )
    with pytest.raises(RuntimeError):
        InviteService.create_admin_invite(tier, "x@example.com")
    assert MembershipInvitation.objects.count() == 0


@pytest.mark.django_db
def test_admin_invite_persists_and_sends(tier, monkeypatch):
    """Happy path: the invitation is created and the email helper is invoked."""
    sent = {}
    monkeypatch.setattr(
        InviteService,
        "send_invite_email",
        classmethod(lambda cls, inv, name: sent.setdefault("to", inv.email) or _FakeOutbox()),
    )
    inv = InviteService.create_admin_invite(tier, "x@example.com", first_name="Pat")
    assert inv.pk and inv.invite_source == "admin" and inv.token
    assert sent["to"] == "x@example.com"
    assert MembershipInvitation.objects.count() == 1


class _FakeOutbox:
    status = "queued"


# --- request / approval queue ---------------------------------------------


@pytest.mark.django_db
def test_submit_request_is_idempotent(tier):
    user = _user("a")
    r1 = RequestService.submit_request(user, tier)
    r2 = RequestService.submit_request(user, tier)
    assert r1.pk == r2.pk
    assert MembershipRequest.objects.filter(customer=user, tier=tier).count() == 1


@pytest.mark.django_db
def test_approve_grants_membership_and_marks_request(tier):
    user = _user("a")
    staff = _user("staff")
    req = RequestService.submit_request(user, tier)
    RequestService.approve(req, staff)
    req.refresh_from_db()
    assert req.status == MembershipRequest.STATUS_APPROVED
    assert req.reviewed_by_id == staff.id and req.reviewed_at is not None
    assert Membership.objects.get(customer=user).is_active_member


@pytest.mark.django_db
def test_reject_marks_request_without_granting(tier):
    user = _user("a")
    staff = _user("staff")
    req = RequestService.submit_request(user, tier)
    RequestService.reject(req, staff, review_note="Not eligible")
    req.refresh_from_db()
    assert req.status == MembershipRequest.STATUS_REJECTED
    assert not Membership.objects.filter(customer=user, status=Membership.STATUS_ACTIVE).exists()


@pytest.mark.django_db
def test_approve_is_noop_when_already_decided(tier):
    """A second reviewer can't re-process a decided request (guards the queue race)."""
    user = _user("a")
    s1, s2 = _user("s1"), _user("s2")
    req = RequestService.submit_request(user, tier)
    RequestService.reject(req, s1)
    RequestService.approve(req, s2)  # should be a no-op
    req.refresh_from_db()
    assert req.status == MembershipRequest.STATUS_REJECTED
    assert req.reviewed_by_id == s1.id

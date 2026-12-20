"""Loyalty points expire — only the unspent part of each lot, and only once.

``LedgerService.expire_points`` had no caller and, had it been called, would
have expired a whole lot at once (spent points included), could drive a balance
negative, and could expire the same lot again. Points now expire lot by lot,
oldest points spent first, from a nightly task that only touches lots whose
expiry date falls after the upgrade. Older lots are the merchant's call
(``manage.py expiry_backlog``).
"""

from datetime import timedelta
from io import StringIO
from unittest.mock import patch

import pytest
from django.conf import settings
from django.core.management import call_command
from django.db.models import F
from django.utils import timezone

from loyalty.models import ExpiryEnforcement, LoyaltyBalance, LoyaltyMember, LoyaltyTransaction
from loyalty.services.ledger_service import ledger_service
from loyalty.services.points_expiry import (
    expire_due_loyalty_points,
    expire_loyalty_points_backlog,
    expiring_points_for_member,
    find_loyalty_points_backlog,
    unspent_points_remaining,
)
from loyalty.tasks import expire_due_points
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db


def _start_expiry_at(when):
    """Pretend the store upgraded (and started enforcing expiry) at ``when``."""
    for kind, _label in ExpiryEnforcement.KIND_CHOICES:
        ExpiryEnforcement.objects.update_or_create(
            kind=kind, defaults={"enforced_from": when, "processed_through": None}
        )


@pytest.fixture
def upgraded_a_month_ago():
    _start_expiry_at(timezone.now() - timedelta(days=30))


@pytest.fixture
def member():
    """A member with an empty, known balance (signup may already have enrolled them)."""
    user = UserFactory()
    member, _ = LoyaltyMember.objects.get_or_create(customer=user, defaults={"is_active": True})
    LoyaltyBalance.objects.update_or_create(
        member=member,
        defaults={
            "available_points": 0,
            "pending_points": 0,
            "lifetime_earned": 0,
            "lifetime_redeemed": 0,
            "lifetime_expired": 0,
        },
    )
    LoyaltyTransaction.objects.filter(member=member).delete()
    return member


def _earn(member, points, expires_in_days=None, status=LoyaltyTransaction.STATUS_AVAILABLE):
    """An earning lot, credited to the balance the way the points engine does."""
    expires_at = None
    if expires_in_days is not None:
        expires_at = timezone.now() + timedelta(days=expires_in_days)
    lot = LoyaltyTransaction.objects.create(
        member=member,
        transaction_type=LoyaltyTransaction.TYPE_EARN,
        points=points,
        status=status,
        description=f"Earned {points}",
        expires_at=expires_at,
    )
    field = "pending_points" if status == LoyaltyTransaction.STATUS_PENDING else "available_points"
    LoyaltyBalance.objects.filter(member=member).update(
        **{field: F(field) + points}, lifetime_earned=F("lifetime_earned") + points
    )
    return lot


def _redeem(member, points):
    return ledger_service.record_redemption(member, points, "Reward")


def _available(member):
    return LoyaltyBalance.objects.get(member=member).available_points


def _expired_rows(member):
    return LoyaltyTransaction.objects.filter(
        member=member, transaction_type=LoyaltyTransaction.TYPE_EXPIRE
    )


class TestOnlyUnspentPointsExpire:
    def test_expired_lot_takes_only_the_unspent_points(self, member, upgraded_a_month_ago):
        lot = _earn(member, 100, expires_in_days=-1)
        _redeem(member, 60)

        result = expire_due_loyalty_points()

        assert result["points_expired"] == 40
        assert _available(member) == 0
        row = _expired_rows(member).get()
        assert row.points == -40
        assert row.reversal_of_id == lot.pk
        assert LoyaltyBalance.objects.get(member=member).lifetime_expired == 40

    def test_fully_spent_lot_expires_nothing(self, member, upgraded_a_month_ago):
        _earn(member, 100, expires_in_days=-1)
        _redeem(member, 100)

        expire_due_loyalty_points()

        assert not _expired_rows(member).exists()
        assert _available(member) == 0

    def test_points_earned_after_the_lot_are_not_expired(self, member, upgraded_a_month_ago):
        _earn(member, 100, expires_in_days=-1)
        _redeem(member, 100)
        _earn(member, 50)

        expire_due_loyalty_points()

        assert not _expired_rows(member).exists()
        assert _available(member) == 50

    def test_oldest_points_are_spent_first(self, member, upgraded_a_month_ago):
        _earn(member, 100, expires_in_days=-1)
        _earn(member, 100, expires_in_days=200)
        _redeem(member, 30)

        expire_due_loyalty_points()

        assert _available(member) == 100

    def test_expiry_never_takes_the_balance_below_zero(self, member, upgraded_a_month_ago):
        _earn(member, 100, expires_in_days=-1)
        # A balance already short of the lot (an older bug, a manual correction).
        LoyaltyBalance.objects.filter(member=member).update(available_points=30)

        expire_due_loyalty_points()

        assert _available(member) == 0
        assert _expired_rows(member).get().points == -30

    def test_lot_not_yet_due_is_left_alone(self, member, upgraded_a_month_ago):
        _earn(member, 100, expires_in_days=5)

        expire_due_loyalty_points()

        assert _available(member) == 100

    def test_pending_points_are_not_expired(self, member, upgraded_a_month_ago):
        _earn(member, 100, expires_in_days=-1, status=LoyaltyTransaction.STATUS_PENDING)

        expire_due_loyalty_points()

        assert not _expired_rows(member).exists()

    def test_scheduled_task_expires_due_points(self, member, upgraded_a_month_ago):
        _earn(member, 100, expires_in_days=-1)

        result = expire_due_points()

        assert result["points_expired"] == 100
        assert _available(member) == 0

    def test_points_expiry_runs_on_the_beat_schedule(self):
        tasks = {entry["task"] for entry in settings.CELERY_BEAT_SCHEDULE.values()}
        assert "loyalty.expire_due_points" in tasks
        assert "referrals.expire_old_rewards" in tasks


class TestNeverExpiredTwice:
    def test_running_the_sweep_twice_expires_nothing_twice(self, member, upgraded_a_month_ago):
        _earn(member, 100, expires_in_days=-1)
        _earn(member, 70)
        _redeem(member, 20)

        first = expire_due_loyalty_points()
        _start_expiry_at(ExpiryEnforcement.objects.get(kind="loyalty_points").enforced_from)
        second = expire_due_loyalty_points()  # progress mark reset: every lot looked at again

        assert first["points_expired"] == 80
        assert second["points_expired"] == 0
        assert _available(member) == 70
        assert _expired_rows(member).count() == 1

    def test_expiring_a_lot_directly_twice_expires_it_once(self, member):
        lot = _earn(member, 100, expires_in_days=-1)

        ledger_service.expire_points(lot)
        assert ledger_service.expire_points(lot) is None

        assert _available(member) == 0
        assert _expired_rows(member).count() == 1

    def test_revoked_lot_does_not_expire(self, member, upgraded_a_month_ago):
        lot = _earn(member, 100, expires_in_days=-1)
        _earn(member, 100)
        ledger_service.create_reversal(lot, reason="Order refunded")

        expire_due_loyalty_points()

        assert not _expired_rows(member).exists()
        assert _available(member) == 100

    def test_expired_lot_is_not_revoked_again_by_a_later_refund(self, member):
        lot = _earn(member, 100, expires_in_days=-1)
        _earn(member, 100)
        ledger_service.expire_points(lot)

        with pytest.raises(ValueError, match="already reversed"):
            ledger_service.create_reversal(lot, reason="Order refunded")

        assert _available(member) == 100


class TestOneFailureNeverStopsTheOthers:
    def test_one_failing_lot_does_not_stop_the_others(self, member, upgraded_a_month_ago):
        failing = _earn(member, 100, expires_in_days=-2)
        other_member = LoyaltyMember.objects.get_or_create(
            customer=UserFactory(), defaults={"is_active": True}
        )[0]
        LoyaltyTransaction.objects.filter(member=other_member).delete()
        LoyaltyBalance.objects.update_or_create(
            member=other_member, defaults={"available_points": 0, "lifetime_earned": 0}
        )
        _earn(other_member, 50, expires_in_days=-1)

        real_expire = ledger_service.expire_points

        def flaky(lot):
            if lot.pk == failing.pk:
                raise RuntimeError("database hiccup")
            return real_expire(lot)

        with patch.object(ledger_service, "expire_points", side_effect=flaky):
            result = expire_due_loyalty_points()

        assert result["failed"] == 1
        assert result["points_expired"] == 50
        assert _available(other_member) == 0
        assert _available(member) == 100

        # The progress mark stopped before the failed lot, so the next run retries it.
        retry = expire_due_loyalty_points()
        assert retry["points_expired"] == 100
        assert _available(member) == 0


class TestBacklogBeforeTheUpgrade:
    def test_points_that_expired_before_the_upgrade_are_left_for_the_merchant(
        self, member, upgraded_a_month_ago
    ):
        _earn(member, 100, expires_in_days=-90)

        expire_due_loyalty_points()

        assert _available(member) == 100
        assert not _expired_rows(member).exists()

    def test_backlog_lists_unspent_old_points(self, member, upgraded_a_month_ago):
        old = _earn(member, 100, expires_in_days=-90)
        _redeem(member, 25)

        backlog = find_loyalty_points_backlog()

        assert [(e["lot"].pk, e["unspent"]) for e in backlog] == [(old.pk, 75)]

    def test_backlog_report_changes_nothing(self, member, upgraded_a_month_ago):
        _earn(member, 100, expires_in_days=-90)
        out = StringIO()

        call_command("expiry_backlog", "--only", "points", stdout=out)

        assert member.customer.email in out.getvalue()
        assert "100 points" in out.getvalue()
        assert "Nothing was changed" in out.getvalue()
        assert _available(member) == 100

    def test_backlog_apply_expires_old_unspent_points_once(self, member, upgraded_a_month_ago):
        _earn(member, 100, expires_in_days=-90)
        _redeem(member, 25)

        call_command("expiry_backlog", "--only", "points", "--apply", stdout=StringIO())
        again = expire_loyalty_points_backlog()

        assert _available(member) == 0
        assert again["points_expired"] == 0
        assert _expired_rows(member).count() == 1


class TestWhatTheCustomerSees:
    def test_dashboard_expiring_points_exclude_spent_points(self, member, upgraded_a_month_ago):
        lot = _earn(member, 100, expires_in_days=10)
        _redeem(member, 70)

        assert unspent_points_remaining(lot, _available(member)) == 30
        assert expiring_points_for_member(member, within_days=30) == 30


@pytest.mark.django_db
class TestExpiryReminders:
    """The 30/15/7 day reminders follow the same rules as expiry itself."""

    @pytest.fixture
    def campaign(self):
        from loyalty.models import LoyaltyCampaign

        return LoyaltyCampaign.objects.create(
            name="Expiring",
            slug="expiring-reminder",
            campaign_type=LoyaltyCampaign.TYPE_TRIGGER,
            trigger_event=LoyaltyCampaign.EVENT_POINTS_EXPIRING,
            is_active=True,
            status=LoyaltyCampaign.STATUS_ACTIVE,
            target_all_members=True,
            actions=[],
        )

    def _remind(self):
        from loyalty.tasks import trigger_expiring_points_campaigns

        with patch(
            "loyalty.services.campaign_orchestrator.CampaignOrchestrator.trigger_event",
            return_value={"triggered": 1},
        ) as trigger:
            trigger_expiring_points_campaigns()
        return [call.kwargs["context"] for call in trigger.call_args_list]

    def test_reminder_shows_only_the_unspent_points_of_a_partly_spent_lot(
        self, member, campaign, upgraded_a_month_ago
    ):
        _earn(member, 100, expires_in_days=7)
        _redeem(member, 30)

        contexts = self._remind()

        assert [c["expiring_points"] for c in contexts] == [70]

    def test_a_fully_spent_lot_gets_no_reminder(self, member, campaign, upgraded_a_month_ago):
        _earn(member, 100, expires_in_days=7)
        _redeem(member, 100)

        assert self._remind() == []

    def test_a_backlog_lot_gets_no_reminder(self, member, campaign):
        _start_expiry_at(timezone.now() + timedelta(days=60))
        _earn(member, 100, expires_in_days=7)

        assert self._remind() == []

"""
Only staff who may change subscriptions can use the subscription list's actions.

Cancelling, pausing, resuming and approving a pairing as grandfathered change a
subscription, so each needs the "change" permission on subscriptions (granted by the
payments category at "full"). Staff with "view" access to payments, even with full access
to orders, get nothing done: the actions are not offered, and posting one changes nothing.
"""

import pytest
from django.contrib.auth.models import Group
from django.urls import reverse

from staff_roles.models import StaffRole
from staff_roles.services import invalidate_user_cache
from subscriptions.models import CustomerSubscription
from subscriptions.tests.billing_steps import Plans
from subscriptions.tests.fake_gateway import fake_gateway
from tests.factories import UserFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

ACTIONS = [
    "cancel_subscriptions",
    "pause_subscriptions",
    "resume_subscriptions",
    "approve_as_grandfathered",
]


@pytest.fixture
def gateway():
    with fake_gateway() as gateway:
        yield gateway


@pytest.fixture
def plans():
    return Plans()


def _staff(client, **categories):
    user = UserFactory(is_staff=True)
    group = Group.objects.create(name=f"Role {user.pk}")
    StaffRole.objects.create(
        group=group,
        display_name="Clerk",
        can_access_admin=True,
        permission_categories=categories,
    )
    user.groups.add(group)
    invalidate_user_cache(user)
    client.force_login(user, backend="django.contrib.auth.backends.ModelBackend")
    return client


def _offered_actions(client):
    page = client.get(reverse("admin:subscriptions_customersubscription_changelist"))
    assert page.status_code == 200
    html = page.content.decode()
    return {action for action in ACTIONS if f'value="{action}"' in html}


def _run(client, action, subscription):
    return client.post(
        reverse("admin:subscriptions_customersubscription_changelist"),
        {"action": action, "_selected_action": [subscription.pk], "index": 0},
    )


def _state(subscription):
    subscription.refresh_from_db()
    return (subscription.status, subscription.cancellation_type, dict(subscription.metadata))


@pytest.mark.parametrize(
    "categories",
    [
        {"orders": "full", "payments": "view"},  # the probe's clerk
        {"payments": "view"},
    ],
)
@pytest.mark.parametrize("action", ACTIONS)
def test_staff_who_may_only_view_subscriptions_get_nothing_done(
    plans, gateway, client, categories, action
):
    subscription = plans.subscription(plans.premium, due=False)
    if action in ("resume_subscriptions", "approve_as_grandfathered"):
        CustomerSubscription.objects.filter(pk=subscription.pk).update(
            status="paused",
            metadata={"held_for_review": {"reason": "plan_not_offered"}, "offer_review": {}},
        )
    before = _state(subscription)
    staff = _staff(client, **categories)

    assert _offered_actions(staff) == set()
    answer = _run(staff, action, subscription)

    assert answer.status_code in (200, 302, 403)
    assert _state(subscription) == before


def test_staff_who_manage_payments_can_use_the_actions(plans, gateway, client):
    """The control: full access to payments."""
    subscription = plans.subscription(plans.premium, due=False)
    staff = _staff(client, payments="full")

    assert _offered_actions(staff) == set(ACTIONS)
    _run(staff, "pause_subscriptions", subscription)

    subscription.refresh_from_db()
    assert subscription.status == "paused"

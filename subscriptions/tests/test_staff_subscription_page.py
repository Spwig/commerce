"""
Staff can open and save a subscription that has billing cycles.

The staff subscription page lists the subscription's billing cycles. It crashed for any
subscription with one. It now opens, shows each cycle and its status, and saving a
change on the page leaves the billing cycles exactly as they were.
"""

from datetime import timedelta

import pytest
from django.contrib.auth.models import Group
from django.urls import reverse
from django.utils import timezone

from staff_roles.models import StaffRole
from staff_roles.services import invalidate_user_cache
from subscriptions.models import CustomerSubscription
from subscriptions.tests.billing_steps import Plans, failed_renewal, renew
from subscriptions.tests.fake_gateway import fake_gateway
from subscriptions.tests.test_admin_change_form import _scrape_form_data
from tests.factories import UserFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

MODEL_BACKEND = "django.contrib.auth.backends.ModelBackend"


@pytest.fixture
def gateway():
    with fake_gateway() as gateway:
        yield gateway


@pytest.fixture
def billed(gateway):
    """A subscription with a paid renewal, then a declined one."""
    plans = Plans()
    subscription = plans.subscription(plans.standard)
    assert renew(subscription).status == "successful"
    past = timezone.now() - timedelta(minutes=1)
    CustomerSubscription.objects.filter(pk=subscription.pk).update(
        current_period_end=past, next_billing_date=past
    )
    failed_renewal(subscription, gateway, "declined")
    return subscription


def _cycles(subscription):
    return list(
        subscription.billing_logs.order_by("cycle_number").values_list(
            "cycle_number", "status", "total_amount", "error_message", "retry_count"
        )
    )


def _staff_who_manage_payments():
    user = UserFactory(is_staff=True)
    group = Group.objects.create(name=f"subscriptions-page-{user.pk}")
    StaffRole.objects.create(
        group=group, display_name="Payments", permission_categories={"payments": "full"}
    )
    user.groups.add(group)
    invalidate_user_cache(user)
    return user


@pytest.mark.parametrize("who", ["superuser", "staff who manage payments"])
def test_staff_open_a_subscription_with_billing_cycles(billed, client, who):
    user = UserFactory(staff=True) if who == "superuser" else _staff_who_manage_payments()
    client.force_login(user, backend=MODEL_BACKEND)

    page = client.get(reverse("admin:subscriptions_customersubscription_change", args=[billed.pk]))

    assert page.status_code == 200
    html = page.content.decode()
    assert "Successful" in html
    assert "Failed" in html
    assert "Your card was declined." in html


def test_saving_the_page_keeps_the_billing_cycles(billed, client):
    client.force_login(UserFactory(staff=True), backend=MODEL_BACKEND)
    url = reverse("admin:subscriptions_customersubscription_change", args=[billed.pk])
    before = _cycles(billed)
    data = _scrape_form_data(client.get(url).content.decode(), "customersubscription_form")
    data["cancellation_reason"] = "Noted by staff"
    data["_continue"] = "1"

    saved = client.post(url, data)

    assert saved.status_code == 302, saved.content.decode()[:2000]
    billed.refresh_from_db()
    assert billed.cancellation_reason == "Noted by staff"
    assert _cycles(billed) == before

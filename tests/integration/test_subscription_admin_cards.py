"""
The cards on the plan and subscription lists show the right numbers everywhere.

Three views render the same cards: the page itself, the admin's own AJAX answer and
the filter panel. Each of them has to supply the numbers.
"""

from decimal import Decimal

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from djmoney.money import Money

from subscriptions.models import PlanAddon
from tests.factories import (
    BillingCycleLogFactory,
    CustomerSubscriptionFactory,
    PlanPricingTierFactory,
    SubscriptionPlanFactory,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

AJAX = {"X-Requested-With": "XMLHttpRequest"}


@pytest.fixture
def staff(client, admin_user, site_settings):
    client.force_login(admin_user, backend="django.contrib.auth.backends.ModelBackend")
    return client


def _pages(staff, model, filter_view):
    """The HTML of the same list from all three views."""
    changelist = reverse(f"admin:subscriptions_{model}_changelist")
    return {
        "page": staff.get(changelist).content.decode(),
        "admin ajax": staff.get(changelist, {"ajax": "1"}).content.decode(),
        "filter panel": staff.get(reverse(filter_view), headers=AJAX).json()["html"],
    }


def _stat(html, label):
    """The value next to a label on the only card."""
    after = html.split(f'<span class="list-row-card-stat-label">{label}</span>')
    assert len(after) == 2, f"{label}: expected one card"
    value = after[1].split('<span class="list-row-card-stat-value">')[1]
    return value.split("</span>")[0].strip()


def _plan():
    plan = SubscriptionPlanFactory()
    tiers = [PlanPricingTierFactory(plan=plan, is_default=i == 0) for i in range(3)]
    for name in ("Gift wrap", "Priority"):
        PlanAddon.objects.create(plan=plan, name=name, price=Money(5, "USD"))
    for status in ("active", "trial", "cancelled"):
        CustomerSubscriptionFactory(plan=plan, pricing_tier=tiers[0], status=status)
    return plan


def test_plan_cards_show_the_same_numbers_in_every_view(staff):
    _plan()
    pages = _pages(staff, "subscriptionplan", "subscriptions:filter_subscription_plans")
    for view, html in pages.items():
        assert _stat(html, "Active Subscriptions") == "2", view
        assert _stat(html, "Pricing Tiers") == "3", view
        assert _stat(html, "Add-ons") == "2", view
        assert "View pricing tiers" in html and "View add-ons" in html, view


def test_subscription_cards_show_what_was_paid_in_every_view(staff):
    subscription = CustomerSubscriptionFactory()
    for _ in range(2):
        BillingCycleLogFactory(subscription=subscription, total_amount=Money("25.50", "USD"))
    BillingCycleLogFactory(subscription=subscription, failed=True)
    assert subscription.total_amount_paid() == Decimal("51.00")

    pages = _pages(staff, "customersubscription", "subscriptions:filter_customer_subscriptions")
    for view, html in pages.items():
        assert _stat(html, "Total Paid").endswith("51.00"), view


@pytest.mark.parametrize("name", ["plan", "product", "payment-provider"])
def test_a_malformed_filter_is_refused_without_an_error_page(staff, name):
    answer = staff.get(
        reverse("subscriptions:filter_customer_subscriptions"), {name: "abc"}, headers=AJAX
    )
    assert answer.status_code == 400


@pytest.mark.parametrize(
    "create, view",
    [
        (_plan, "subscriptions:filter_subscription_plans"),
        (CustomerSubscriptionFactory, "subscriptions:filter_customer_subscriptions"),
    ],
)
def test_more_cards_do_not_need_more_queries(staff, create, view):
    def queries():
        # The lower of two requests in a row: a short-lived cache (GeoIP rules, site settings)
        # that expires mid-test costs the first one a query or two. A query per card would
        # show in both.
        counts = []
        for _ in range(2):
            with CaptureQueriesContext(connection) as captured:
                assert staff.get(reverse(view), headers=AJAX).status_code == 200
            counts.append(len(captured))
        return min(counts)

    create()
    queries()  # fills the caches
    one = queries()
    create()
    create()
    assert queries() == one

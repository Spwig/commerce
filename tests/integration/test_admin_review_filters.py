"""
Merchants can find what went wrong before 1.9.1 on the lists they use.

These pages have a filter panel of their own. Filters of the standard admin are not shown.
"""

import pytest
from django.urls import reverse

from affiliate.models import Commission, OrderReferral
from subscriptions.events import SubscriptionEventType
from subscriptions.models import SubscriptionWebhookEvent
from tests.factories import BillingCycleLogFactory, CustomerSubscriptionFactory, OrderFactory
from tests.integration.test_affiliate_referrals import _link

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


@pytest.fixture
def staff(client, admin_user, site_settings):
    client.force_login(admin_user, backend="django.contrib.auth.backends.ModelBackend")
    return client


def _filtered(staff, name, **params):
    answer = staff.get(reverse(name), params, headers={"X-Requested-With": "XMLHttpRequest"})
    assert answer.status_code == 200, answer.content
    return answer.json()


def test_commissions_by_the_customers_own_click(staff):
    link = _link()
    with_click, without = (
        Commission.objects.create(
            affiliate=link.affiliate, program=link.program, order=OrderFactory(), amount=5
        )
        for _ in range(2)
    )
    OrderReferral.objects.create(order=with_click.order, link=link)

    page = staff.get(reverse("admin:affiliate_commission_changelist")).content.decode()
    assert 'id="filter-own-click"' in page

    for value, expected in (("yes", with_click), ("no", without)):
        result = _filtered(staff, "affiliate_admin:filter_commissions", **{"own-click": value})
        assert result["count"] == 1
        assert expected.order.order_number in result["html"]


def test_subscriptions_whose_first_order_was_never_paid(staff):
    paid = OrderFactory(payment_status="paid")
    unpaid = OrderFactory(payment_status="unpaid")
    for order in (paid, unpaid):
        CustomerSubscriptionFactory(user=order.user, originating_order=order)

    page = staff.get(reverse("admin:subscriptions_customersubscription_changelist"))
    assert 'id="filter-first-order"' in page.content.decode()

    name = "subscriptions:filter_customer_subscriptions"
    assert _filtered(staff, name)["count"] == 2
    result = _filtered(staff, name, **{"first-order": "unpaid"})
    assert result["count"] == 1
    assert unpaid.user.email in result["html"]


def test_subscriptions_with_no_payment_recorded(staff):
    """Started through the 1.9.1 API or added by staff, or with an order nobody paid."""
    unpaid = [
        CustomerSubscriptionFactory(),  # no order: the API, or added in the admin
        CustomerSubscriptionFactory(originating_order=OrderFactory(payment_status="unpaid")),
        CustomerSubscriptionFactory(originating_order=OrderFactory(payment_status="refunded")),
    ]
    declined = CustomerSubscriptionFactory()
    BillingCycleLogFactory(subscription=declined, failed=True)
    unpaid.append(declined)

    paid = [
        CustomerSubscriptionFactory(originating_order=OrderFactory(payment_status="paid")),
        CustomerSubscriptionFactory(
            originating_order=OrderFactory(payment_status="partially_refunded")
        ),
    ]
    renewed = CustomerSubscriptionFactory()
    BillingCycleLogFactory(subscription=renewed, status="successful")
    confirmed = CustomerSubscriptionFactory(provider_mode="native")
    SubscriptionWebhookEvent.objects.create(
        event_id="evt_paid_by_the_provider",
        event_type=SubscriptionEventType.PAYMENT_SUCCEEDED.value,
        source="webhook",
        subscription=confirmed,
        status="processed",
    )
    paid += [renewed, confirmed]

    page = staff.get(reverse("admin:subscriptions_customersubscription_changelist"))
    assert '<option value="no_payment">No payment recorded</option>' in page.content.decode()

    name = "subscriptions:filter_customer_subscriptions"
    result = _filtered(staff, name, **{"first-order": "no_payment"})
    assert result["count"] == len(unpaid)
    for subscription in unpaid:
        assert subscription.user.email in result["html"]
    for subscription in paid:
        assert subscription.user.email not in result["html"]

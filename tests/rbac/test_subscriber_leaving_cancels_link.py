"""A subscriber set to unsubscribed, complained or bounced loses any unused confirmation link.

Whoever records it, staff in the admin or code saving the subscriber (an import, for one),
a link that waits must not be able to opt them back in. Saving them without a change of
status keeps the link.
"""

from unittest import mock

import pytest
from django.urls import reverse

from email_marketing.models import Subscriber
from email_marketing.services.subscriptions import confirm_subscription, subscribe_email
from tests.rbac.test_users_role_limits import _filled_in

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("no_background_work")]

LEAVING = [
    Subscriber.STATUS_UNSUBSCRIBED,
    Subscriber.STATUS_COMPLAINED,
    Subscriber.STATUS_BOUNCED,
]


@pytest.fixture(autouse=True)
def double_opt_in():
    with (
        mock.patch.object(Subscriber, "_double_opt_in_required", return_value=True),
        mock.patch("email_marketing.services.subscriptions._queue_confirmation"),
    ):
        yield


def pending(email="waiting@example.com"):
    subscribe_email(email)
    sub = Subscriber.objects.get(email=email)
    assert sub.status == Subscriber.STATUS_PENDING and sub.verification_token
    return sub


def asked_again(email="again@example.com"):
    """Someone who confirmed, left, and whose address was submitted again."""
    sub = pending(email)
    assert confirm_subscription(sub.verification_token) is not None
    sub.refresh_from_db()
    sub.status = Subscriber.STATUS_UNSUBSCRIBED
    sub.save()
    subscribe_email(email)
    sub.refresh_from_db()
    assert sub.status == Subscriber.STATUS_UNSUBSCRIBED and sub.verification_token
    return sub


@pytest.mark.parametrize("status", LEAVING)
def test_saving_a_pending_subscriber_with_a_leaving_status_cancels_its_link(status):
    sub = pending()
    token = sub.verification_token

    sub.status = status
    sub.save(update_fields=["status", "updated_at"])

    sub.refresh_from_db()
    assert sub.verification_token == ""
    assert confirm_subscription(token) is None


def test_a_link_to_subscribe_again_survives_the_signup_but_not_a_new_status():
    sub = asked_again()
    token = sub.verification_token

    sub.status = Subscriber.STATUS_BOUNCED
    sub.save()

    sub.refresh_from_db()
    assert sub.verification_token == ""
    assert confirm_subscription(token) is None


def test_saving_without_a_change_of_status_keeps_the_link():
    sub = pending()
    token = sub.verification_token

    sub.first_name = "Lee"
    sub.save()
    sub.save(update_fields=["first_name", "updated_at"])

    sub.refresh_from_db()
    assert sub.verification_token == token


def test_staff_setting_the_status_in_the_admin_cancels_the_link(signed_in, owner):
    sub = pending()
    token = sub.verification_token
    client = signed_in(owner)
    url = reverse("admin:email_marketing_subscriber_change", args=[sub.pk])

    response = client.post(url, _filled_in(client.get(url), status=Subscriber.STATUS_UNSUBSCRIBED))

    assert response.status_code == 302, response.context["adminform"].form.errors
    sub.refresh_from_db()
    assert sub.status == Subscriber.STATUS_UNSUBSCRIBED
    assert sub.verification_token == ""
    assert confirm_subscription(token) is None

"""
The Community and Spwig services sign-in hand-over is for staff only.

/admin/community/ and /admin/sso/redirect/ hand the signed-in person over to the
Spwig community forum and other Spwig services as one of the store's merchants,
and on first use register the store with the sign-in broker. A signed-in
customer is sent to the admin sign-in page instead, with nothing handed over and
nothing registered; every staff member, whatever their role, is handed over as
themselves.
"""

from unittest import mock
from urllib.parse import parse_qs, urlparse

import jwt
import pytest
from allauth.account.models import EmailAddress
from django.urls import reverse

from tests.factories import UserFactory

pytestmark = [pytest.mark.django_db]

BROKER_SECRET = "store-secret-from-the-sign-in-broker-0123456789"
SERVICES_QUERY = {
    "client_id": "sso-broker",
    "redirect_uri": "https://sso.spwig.com/sso/callback/",
    "state": "broker-state",
}
HAND_OVERS = {
    "community": ("community_redirect", {}),
    "spwig services": ("sso_redirect", SERVICES_QUERY),
}


def _verified(user):
    EmailAddress.objects.create(user=user, email=user.email, verified=True, primary=True)
    return user


@pytest.fixture
def registered_store(site_settings, django_site):
    """A store already registered with the sign-in broker (no network on hand-over)."""
    site_settings.community_merchant_id = "merchant-123"
    site_settings.community_client_secret = BROKER_SECRET
    site_settings.save(
        update_fields=["community_merchant_id", "community_client_secret"], skip_validation=True
    )
    return site_settings


@pytest.fixture
def unregistered_store(site_settings, django_site):
    return site_settings


def _token_in(location):
    query = parse_qs(urlparse(location).query)
    return jwt.decode(query["token"][0], BROKER_SECRET, algorithms=["HS256"])


@pytest.mark.parametrize("hand_over", HAND_OVERS)
def test_signed_in_customer_is_sent_to_admin_sign_in_and_not_handed_over(
    signed_in, unregistered_store, hand_over
):
    customer = _verified(UserFactory(username="shopper", email="shopper@shop.test"))
    url_name, query = HAND_OVERS[hand_over]

    with mock.patch("core.views.requests.post") as broker_registration:
        resp = signed_in(customer).get(reverse(url_name), query)

    assert resp.status_code == 302
    assert urlparse(resp["Location"]).path == reverse("admin:login")
    assert "token=" not in resp["Location"]
    broker_registration.assert_not_called()
    unregistered_store.refresh_from_db()
    assert not unregistered_store.community_merchant_id


@pytest.mark.parametrize("hand_over", HAND_OVERS)
def test_staff_member_with_any_role_is_handed_over_as_themselves(
    signed_in, staff_with_role, registered_store, hand_over
):
    staff = staff_with_role("community-reader", {"content": "view"})
    staff.email = "reader@staff.test.invalid"
    staff.save(update_fields=["email"])
    _verified(staff)
    url_name, query = HAND_OVERS[hand_over]

    resp = signed_in(staff).get(reverse(url_name), query)

    assert resp.status_code == 302
    claims = _token_in(resp["Location"])
    assert claims["email"] == staff.email
    assert claims["merchant_id"] == "merchant-123"


@pytest.mark.parametrize("hand_over", HAND_OVERS)
def test_store_owner_is_handed_over(signed_in, owner, registered_store, hand_over):
    _verified(owner)
    url_name, query = HAND_OVERS[hand_over]

    resp = signed_in(owner).get(reverse(url_name), query)

    assert resp.status_code == 302
    assert _token_in(resp["Location"])["email"] == owner.email


@pytest.mark.parametrize(
    "local_broker",
    ["http://localhost:8000/sso/callback/", "http://127.0.0.1:8000/sso/callback/"],
    ids=["localhost", "loopback-ip"],
)
@pytest.mark.parametrize("debug", [False, True], ids=["production", "development"])
def test_services_hand_over_to_a_local_broker_only_in_development(
    settings, signed_in, owner, registered_store, local_broker, debug
):
    settings.DEBUG = debug
    _verified(owner)

    resp = signed_in(owner).get(
        reverse("sso_redirect"), {**SERVICES_QUERY, "redirect_uri": local_broker}
    )

    if debug:
        assert resp.status_code == 302
        assert resp["Location"].startswith(local_broker)
    else:
        assert resp.status_code == 400
        assert resp.json()["error"] == "invalid_redirect_uri"
        assert "token=" not in resp.content.decode()

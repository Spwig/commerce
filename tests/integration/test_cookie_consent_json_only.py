"""Cookie consent is recorded only from the banner's JSON post.

The consent log names the signed-in visitor, and the endpoint skips the CSRF check
so the banner works on a first visit. A form or text/plain post from another page
on the same site could therefore record "accept all" against a signed-in
customer. A page on another origin cannot send a JSON post without a preflight,
so the endpoint now takes JSON only.
"""

import json
from urllib.parse import urlencode

import pytest
from django.core.cache import cache
from django.test import Client
from django.test.client import BOUNDARY, MULTIPART_CONTENT, encode_multipart
from django.urls import reverse

from core.models import CookieConsentLog
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db

MODEL_BACKEND = "django.contrib.auth.backends.ModelBackend"
ACCEPT_ALL = {"analytics": True, "marketing": True, "functional": True}


@pytest.fixture(autouse=True)
def _fresh_rate_limit():
    """The endpoint allows ten posts a minute per IP, counted in the shared cache."""
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def customer():
    return UserFactory(username="consent-customer")


@pytest.fixture
def customer_browser(customer):
    client = Client(enforce_csrf_checks=True)
    client.force_login(customer, backend=MODEL_BACKEND)
    return client


NOT_JSON = {
    "text/plain": (json.dumps(ACCEPT_ALL), "text/plain"),
    "form": (urlencode(dict.fromkeys(ACCEPT_ALL, "true")), "application/x-www-form-urlencoded"),
    "multipart": (
        encode_multipart(BOUNDARY, dict.fromkeys(ACCEPT_ALL, "true")),
        MULTIPART_CONTENT,
    ),
}


@pytest.mark.parametrize("encoding", list(NOT_JSON))
def test_a_consent_post_not_sent_as_json_is_refused_and_not_recorded(
    customer, customer_browser, encoding
):
    body, content_type = NOT_JSON[encoding]

    response = customer_browser.generic(
        "POST", reverse("cookie_consent"), body, content_type=content_type
    )

    assert response.status_code == 415
    assert response.json() == {"ok": False, "error": "unsupported_media_type"}
    assert not CookieConsentLog.objects.filter(user=customer).exists()


@pytest.mark.parametrize("content_type", ["application/json", "application/json; charset=utf-8"])
def test_the_banners_json_post_records_consent_for_the_signed_in_visitor(
    customer, customer_browser, content_type
):
    response = customer_browser.post(
        reverse("cookie_consent"), json.dumps(ACCEPT_ALL), content_type=content_type
    )

    assert response.status_code == 200, response.content
    record = CookieConsentLog.objects.get(user=customer)
    assert record.action == "accept_all"
    assert record.consent_data == {"necessary": True, **ACCEPT_ALL}


def test_a_first_visit_without_a_csrf_cookie_can_still_record_consent():
    visitor = Client(enforce_csrf_checks=True)
    choices = {"analytics": False, "marketing": False, "functional": False}
    earlier = list(CookieConsentLog.objects.values_list("pk", flat=True))

    response = visitor.post(
        reverse("cookie_consent"), json.dumps(choices), content_type="application/json"
    )

    assert response.status_code == 200, response.content
    record = CookieConsentLog.objects.exclude(pk__in=earlier).get()
    assert (record.action, record.user) == ("reject_all", None)

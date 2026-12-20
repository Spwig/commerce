"""The tokens in a subscriber's links are for the subscriber.

Whoever holds a confirmation or unsubscribe token can confirm or end a subscription as if
the person had. Staff other than the owner neither see these tokens, nor search or filter
a list by them, since a search or a filter answers questions about the value. The same
goes for the code of an SMS verification.
"""

from types import SimpleNamespace

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone

from accounts.models import CommunicationPreference
from blog.models import BlogSubscriber
from email_marketing.models import Subscriber
from tests.rbac.test_users_role_limits import _filled_in

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integrity,
    pytest.mark.usefixtures("no_background_work"),
]

XHR = {"HTTP_X_REQUESTED_WITH": "XMLHttpRequest"}
EMAIL = "jane@customer.test.invalid"
VERIFY = "verify-" + "v" * 36
UNSUBSCRIBE = "leave-" + "u" * 37
SMS_CODE = "482913"


def _newsletter_subscriber():
    return Subscriber.objects.create(
        site_id=1,
        email=EMAIL,
        status=Subscriber.STATUS_PENDING,
        verification_token=VERIFY,
        unsubscribe_token=UNSUBSCRIBE,
        consent_timestamp=timezone.now(),
    )


def _blog_subscriber():
    return BlogSubscriber.objects.create(
        email=EMAIL,
        name="Jane",
        verification_status="pending",
        verification_token=VERIFY,
        unsubscribe_token=UNSUBSCRIBE,
    )


def _preferences():
    user = get_user_model().objects.create_user("jane", EMAIL, "not-a-real-password")
    prefs, _ = CommunicationPreference.get_or_create_for_user(user)
    CommunicationPreference.objects.filter(pk=prefs.pk).update(
        unsubscribe_token=UNSUBSCRIBE, sms_verification_code=SMS_CODE
    )
    prefs.refresh_from_db()
    return prefs


# list -> (model, the staff category that opens it, make a row, its tokens)
LISTS = {
    "newsletter subscribers": (
        Subscriber,
        "marketing",
        _newsletter_subscriber,
        {"verification_token": VERIFY, "unsubscribe_token": UNSUBSCRIBE},
    ),
    "blog subscribers": (
        BlogSubscriber,
        "content",
        _blog_subscriber,
        {"verification_token": VERIFY, "unsubscribe_token": UNSUBSCRIBE},
    ),
    "communication preferences": (
        CommunicationPreference,
        "customers",
        _preferences,
        {"unsubscribe_token": UNSUBSCRIBE},
    ),
}
TOKEN_FIELDS = [(name, field) for name, (_m, _c, _r, tokens) in LISTS.items() for field in tokens]


@pytest.fixture
def row(django_site, site_settings):
    def _make(name):
        model, category, make, tokens = LISTS[name]
        return SimpleNamespace(model=model, category=category, obj=make(), tokens=tokens)

    return _make


def _url(model, page, obj=None):
    opts = model._meta
    args = [obj.pk] if obj is not None else []
    return reverse(f"admin:{opts.app_label}_{opts.model_name}_{page}", args=args)


def _page(client, listed):
    response = client.get(_url(listed.model, "change", listed.obj))
    assert response.status_code == 200
    html = response.content.decode()
    assert EMAIL in html, "the page itself is open"
    return html


def _listing(client, model, **query):
    """What the caller learns from a list: the kind of answer and the rows."""
    response = client.get(_url(model, "changelist"), query)
    found = response.context["cl"].result_count if response.status_code == 200 else None
    return response.status_code, response.headers.get("Location"), found


def _staff(signed_in, staff_with_role, listed, level):
    return signed_in(staff_with_role("reader", {listed.category: level}))


# ---------------------------------------------------------------------------
# The page of one subscriber
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("level", ["view", "full"])
@pytest.mark.parametrize("name", LISTS)
def test_staff_do_not_see_the_tokens_of_a_subscriber(signed_in, staff_with_role, row, name, level):
    listed = row(name)

    html = _page(_staff(signed_in, staff_with_role, listed, level), listed)

    for token in listed.tokens.values():
        assert token not in html


@pytest.mark.parametrize("name", LISTS)
def test_the_owner_sees_the_tokens_of_a_subscriber(signed_in, owner, row, name):
    listed = row(name)

    html = _page(signed_in(owner), listed)

    for token in listed.tokens.values():
        assert token in html


def test_a_section_that_only_held_the_token_is_left_out_for_staff(
    signed_in, staff_with_role, owner, row
):
    listed = row("communication preferences")
    section = "Unique token for one-click unsubscribe links in marketing emails."

    assert section not in _page(_staff(signed_in, staff_with_role, listed, "full"), listed)
    assert section in _page(signed_in(owner), listed)


def test_staff_with_full_access_can_still_save_preferences(signed_in, staff_with_role, row):
    """Hiding the token does not stop staff from editing the page. (No role may change a
    blog subscriber, so there is no such test for that page.)"""
    listed = row("communication preferences")
    client = _staff(signed_in, staff_with_role, listed, "full")
    url = _url(listed.model, "change", listed.obj)

    response = client.post(url, _filled_in(client.get(url)))

    assert response.status_code == 302, response.context["adminform"].form.errors
    listed.obj.refresh_from_db()
    for field, token in listed.tokens.items():
        assert getattr(listed.obj, field) == token


# ---------------------------------------------------------------------------
# Filters and search
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("level", ["view", "full"])
@pytest.mark.parametrize(("name", "field"), TOKEN_FIELDS)
def test_staff_cannot_filter_a_list_by_a_token(signed_in, staff_with_role, row, name, field, level):
    listed = row(name)
    client = _staff(signed_in, staff_with_role, listed, level)
    assert _listing(client, listed.model)[:2] == (200, None), "the list itself is open"
    token = listed.tokens[field]

    for lookup, guess in ((f"{field}__startswith", token[:10]), (field, token)):
        matching = _listing(client, listed.model, **{lookup: guess})
        not_matching = _listing(client, listed.model, **{lookup: "no-such-value"})
        assert matching == not_matching
        assert matching[0] == 400


@pytest.mark.parametrize(("name", "field"), TOKEN_FIELDS)
def test_the_owner_can_filter_a_list_by_a_token(signed_in, owner, row, name, field):
    listed = row(name)
    client = signed_in(owner)
    token = listed.tokens[field]

    assert _listing(client, listed.model, **{f"{field}__startswith": token[:10]}) == (200, None, 1)
    assert _listing(client, listed.model, **{f"{field}__startswith": "no-such"}) == (200, None, 0)


@pytest.mark.parametrize("level", ["view", "full"])
@pytest.mark.parametrize(("name", "field"), TOKEN_FIELDS)
def test_staff_searching_for_a_token_find_nothing(
    signed_in, staff_with_role, row, name, field, level
):
    listed = row(name)
    client = _staff(signed_in, staff_with_role, listed, level)

    assert _listing(client, listed.model, q=listed.tokens[field]) == (200, None, 0)
    assert _listing(client, listed.model, q=EMAIL) == (200, None, 1), "search itself works"


def test_the_owner_can_search_preferences_by_the_unsubscribe_token(signed_in, owner, row):
    listed = row("communication preferences")

    assert _listing(signed_in(owner), listed.model, q=UNSUBSCRIBE) == (200, None, 1)


def test_the_card_search_of_preferences_does_not_find_a_token(
    signed_in, staff_with_role, owner, row
):
    row("communication preferences")
    url = reverse("filter_communication_preferences")

    for user in (staff_with_role("reader", {"customers": "view"}), owner):
        client = signed_in(user)
        assert client.get(url, {"search": UNSUBSCRIBE}, **XHR).json()["count"] == 0
        assert client.get(url, {"search": EMAIL}, **XHR).json()["count"] == 1


# ---------------------------------------------------------------------------
# The code of an SMS verification
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("level", ["view", "full"])
def test_staff_cannot_filter_preferences_by_an_sms_verification_code(
    signed_in, staff_with_role, row, level
):
    listed = row("communication preferences")
    client = _staff(signed_in, staff_with_role, listed, level)

    for lookup, guess in (
        ("sms_verification_code", SMS_CODE),
        ("sms_verification_code__startswith", "48"),
    ):
        matching = _listing(client, listed.model, **{lookup: guess})
        not_matching = _listing(client, listed.model, **{lookup: "000000"})
        assert matching == not_matching
        assert matching[0] == 400


def test_the_owner_can_filter_preferences_by_an_sms_verification_code(signed_in, owner, row):
    listed = row("communication preferences")
    client = signed_in(owner)

    assert _listing(client, listed.model, sms_verification_code=SMS_CODE) == (200, None, 1)
    assert _listing(client, listed.model, sms_verification_code="000000") == (200, None, 0)

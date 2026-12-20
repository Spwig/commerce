"""A newsletter subscriber's confirmation token is for the subscriber.

Whoever holds it can confirm the subscription as if the subscriber had. Staff other than
the owner neither see it on the subscriber page nor filter the subscriber list by it,
because a filter answers questions about the value.
"""

import pytest
from django.urls import reverse
from django.utils import timezone

from email_marketing.models import Subscriber
from tests.rbac.test_users_role_limits import _filled_in

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integrity,
    pytest.mark.usefixtures("no_background_work"),
]

TOKEN = "confirm-" + "k" * 35
EMAIL = "lead@customer.test.invalid"


@pytest.fixture
def pending(django_site):
    return Subscriber.objects.create(
        site=django_site,
        email=EMAIL,
        status=Subscriber.STATUS_PENDING,
        marketing_opt_in=True,
        verification_token=TOKEN,
        consent_timestamp=timezone.now(),
    )


def _page(client, subscriber):
    response = client.get(reverse("admin:email_marketing_subscriber_change", args=[subscriber.pk]))
    assert response.status_code == 200
    html = response.content.decode()
    assert EMAIL in html, "the subscriber page itself is open"
    return html


def _filtered(client, **query):
    """What the caller learns from a filtered list: the kind of answer and the rows."""
    response = client.get(reverse("admin:email_marketing_subscriber_changelist"), query)
    found = response.context["cl"].result_count if response.status_code == 200 else None
    return response.status_code, response.headers.get("Location"), found


LOOKUPS = ["verification_token__startswith", "verification_token", "verification_token__contains"]


def _guess(lookup):
    return TOKEN if lookup == "verification_token" else TOKEN[:12]


@pytest.mark.parametrize("level", ["view", "full"])
def test_staff_do_not_see_the_confirmation_token_on_the_subscriber_page(
    signed_in, staff_with_role, pending, level
):
    client = signed_in(staff_with_role("marketer", {"marketing": level}))

    assert TOKEN not in _page(client, pending)


def test_the_owner_sees_the_confirmation_token_on_the_subscriber_page(signed_in, owner, pending):
    assert TOKEN in _page(signed_in(owner), pending)


@pytest.mark.parametrize("lookup", LOOKUPS)
@pytest.mark.parametrize("level", ["view", "full"])
def test_staff_cannot_filter_subscribers_by_the_confirmation_token(
    signed_in, staff_with_role, pending, level, lookup
):
    client = signed_in(staff_with_role("marketer", {"marketing": level}))
    assert _filtered(client)[:2] == (200, None), "the list itself is open"

    matching = _filtered(client, **{lookup: _guess(lookup)})
    not_matching = _filtered(client, **{lookup: "no-such-value"})

    assert matching == not_matching
    assert matching[2] is None


@pytest.mark.parametrize("lookup", LOOKUPS)
def test_the_owner_can_filter_subscribers_by_the_confirmation_token(
    signed_in, owner, pending, lookup
):
    client = signed_in(owner)

    assert _filtered(client, **{lookup: _guess(lookup)}) == (200, None, 1)
    assert _filtered(client, **{lookup: "no-such-value"}) == (200, None, 0)


@pytest.mark.parametrize("level", ["view", "full"])
def test_staff_can_still_filter_subscribers_by_status(signed_in, staff_with_role, pending, level):
    """The rule is about the token, not about filtering."""
    client = signed_in(staff_with_role("marketer", {"marketing": level}))

    assert _filtered(client, status__exact=Subscriber.STATUS_PENDING) == (200, None, 1)
    assert _filtered(client, status__exact=Subscriber.STATUS_ACTIVE) == (200, None, 0)


def test_staff_with_full_access_can_still_save_a_subscriber(signed_in, staff_with_role, pending):
    """Hiding the token from the page does not stop staff from editing the subscriber."""
    client = signed_in(staff_with_role("marketer", {"marketing": "full"}))
    url = reverse("admin:email_marketing_subscriber_change", args=[pending.pk])
    data = _filled_in(client.get(url), first_name="Lee")

    response = client.post(url, data)

    assert response.status_code == 302, response.context["adminform"].form.errors
    pending.refresh_from_db()
    assert pending.first_name == "Lee"
    assert pending.verification_token == TOKEN

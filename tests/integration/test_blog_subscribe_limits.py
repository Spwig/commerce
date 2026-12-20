"""
Subscribing to the blog can't be used to mail an address again and again.

The storefront form and the API take any address from anyone. Each visitor address
(REMOTE_ADDR) may subscribe 5 times a minute, counted across the form and the API, signed in
or not; and a verification email goes to one address at most once in 10 minutes, whichever
way the request came.
"""

import json
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from django.core.cache import cache
from django.urls import reverse
from django.utils import timezone

from blog.models import BlogSettings, BlogSubscriber
from tests.factories import UserFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

API = "/api/blog/subscribe/"

# Addresses set aside for documentation, so no real visitor is named
VISITOR = "203.0.113.30"
OTHER_VISITOR = "203.0.113.31"

TOO_MANY = "Too many requests. Please try again in a minute."

# A fixed time for the rate limiter, so a minute can't end mid-test
FROZEN_NOW = 1_900_000_000


@pytest.fixture(autouse=True)
def blog_with_double_opt_in(monkeypatch):
    cache.clear()
    monkeypatch.setattr("django_ratelimit.core.time", SimpleNamespace(time=lambda: FROZEN_NOW))
    BlogSettings.objects.update_or_create(
        pk=1, defaults={"enable_subscriptions": True, "require_double_opt_in": True}
    )
    cache.delete("blog_settings")
    yield
    cache.clear()


@pytest.fixture
def verification_mail(monkeypatch):
    """The verification email task; its ``delay`` records each email queued."""
    task = MagicMock(name="send_blog_verification_email")
    monkeypatch.setattr("blog.tasks.send_blog_verification_email", task)
    return task.delay


def _form(client, email, visitor=VISITOR, **extra):
    return client.post(
        reverse("blog:subscribe"),
        json.dumps({"email": email}),
        content_type="application/json",
        REMOTE_ADDR=visitor,
        **extra,
    )


def _api(client, email, visitor=VISITOR, **extra):
    return client.post(
        API, {"email": email}, content_type="application/json", REMOTE_ADDR=visitor, **extra
    )


def _assert_told_to_wait(response):
    assert response.status_code == 429
    assert response["Retry-After"] == "60"
    assert response.json() == {"success": False, "error": TOO_MANY}


def test_subscribe_requests_are_limited_across_the_form_and_the_api(client, verification_mail):
    answers = [_form(client, f"reader-{n}@example.com") for n in range(3)]
    answers += [_api(client, f"reader-{n}@example.com") for n in range(3, 5)]
    assert [answer.status_code for answer in answers] == [200] * 5

    _assert_told_to_wait(_api(client, "reader-5@example.com"))
    _assert_told_to_wait(_form(client, "reader-6@example.com"))

    assert not BlogSubscriber.objects.filter(
        email__in=["reader-5@example.com", "reader-6@example.com"]
    ).exists()
    assert verification_mail.call_count == 5


def test_x_forwarded_for_does_not_change_the_subscribe_bucket(client, verification_mail):
    for n in range(5):
        response = _api(client, f"reader-{n}@example.com", HTTP_X_FORWARDED_FOR=f"198.51.100.{n}")
        assert response.status_code == 200, n

    _assert_told_to_wait(_api(client, "reader-5@example.com", HTTP_X_FORWARDED_FOR="198.51.100.99"))


def test_another_visitor_can_subscribe_while_one_is_told_to_wait(client, verification_mail):
    for n in range(6):
        _form(client, f"reader-{n}@example.com")
    _assert_told_to_wait(_form(client, "reader-6@example.com"))

    response = _form(client, "reader-7@example.com", visitor=OTHER_VISITOR)

    assert response.status_code == 200
    assert BlogSubscriber.objects.filter(email="reader-7@example.com").exists()


def test_signed_in_callers_are_limited_too(client, verification_mail):
    client.force_login(UserFactory(), backend="django.contrib.auth.backends.ModelBackend")
    for n in range(5):
        assert _api(client, f"reader-{n}@example.com").status_code == 200, n

    _assert_told_to_wait(_api(client, "reader-5@example.com"))


def test_verification_email_goes_to_an_address_at_most_once_in_ten_minutes(
    client, verification_mail
):
    first = _form(client, "reader@example.com")
    subscriber = BlogSubscriber.objects.get(email="reader@example.com")
    assert first.status_code == 200
    verification_mail.assert_called_once_with(subscriber.pk)

    # Asking again for the pending address, by the API or the form, from anywhere
    again_by_api = _api(client, "Reader@Example.com", visitor=OTHER_VISITOR)
    again_by_form = _form(client, "reader@example.com", visitor="203.0.113.32")

    for again in (again_by_api, again_by_form):
        assert again.status_code == 200
        assert again.json()["success"] is True
    verification_mail.assert_called_once_with(subscriber.pk)

    _form(client, "someone-else@example.com")
    assert verification_mail.call_count == 2


def test_verification_email_is_queued_on_the_next_request_if_queueing_failed(
    client, verification_mail
):
    verification_mail.side_effect = [ConnectionError("broker unavailable"), None]
    client.raise_request_exception = False

    failed = _form(client, "reader@example.com")
    retried = _form(client, "reader@example.com")

    assert failed.status_code == 500
    assert retried.status_code == 200
    assert verification_mail.call_count == 2


def test_subscribe_api_documents_its_limits_and_the_429():
    from django.urls import path
    from drf_spectacular.generators import SchemaGenerator

    from blog.api_views import blog_subscribe

    schema = SchemaGenerator(patterns=[path("api/blog/subscribe/", blog_subscribe)]).get_schema(
        request=None, public=True
    )
    operation = schema["paths"][API]["post"]

    assert "5 requests a minute" in operation["description"]
    assert "10 minutes" in operation["description"]
    assert "20 requests per hour per IP" not in operation["description"]
    assert "Retry-After" in operation["responses"]["429"]["headers"]


# ---------------------------------------------------------------------------
# Unsubscribing and subscribing again within 10 minutes
# ---------------------------------------------------------------------------

CHECK_INBOX = "Thank you! If your address needs confirming, we have sent you an email."


def _ten_minutes_pass():
    cache.delete_pattern("blog:verification_mail:*")


@pytest.mark.parametrize("subscribe", [_form, _api])
def test_resubscribing_soon_after_an_email_keeps_its_link_working(
    client, verification_mail, subscribe
):
    assert subscribe(client, "reader@example.com").status_code == 200
    subscriber = BlogSubscriber.objects.get(email="reader@example.com")
    subscriber.unsubscribe()
    subscriber.refresh_from_db()
    emailed_token = subscriber.verification_token

    again = subscribe(client, "reader@example.com")

    assert again.status_code == 200
    assert again.json() == {"success": True, "message": CHECK_INBOX}
    verification_mail.assert_called_once()  # Only the first email
    subscriber.refresh_from_db()
    # Nothing changes until a link is confirmed: they stay unsubscribed, and a link from
    # before they left is not one that subscribes them again
    assert subscriber.is_active is False
    assert subscriber.verification_token == emailed_token
    client.post(reverse("blog:verify", args=[emailed_token]))
    subscriber.refresh_from_db()
    assert subscriber.is_active is False


@pytest.mark.parametrize("subscribe", [_form, _api])
def test_resubscribing_later_sends_a_new_link(client, verification_mail, subscribe):
    subscribe(client, "reader@example.com")
    subscriber = BlogSubscriber.objects.get(email="reader@example.com")
    emailed_token = subscriber.verification_token
    subscriber.unsubscribe()
    _ten_minutes_pass()

    again = subscribe(client, "reader@example.com")

    assert again.json() == {"success": True, "message": CHECK_INBOX}
    assert verification_mail.call_count == 2
    subscriber.refresh_from_db()
    assert subscriber.is_active is False  # until they confirm the new link
    assert subscriber.verification_token not in ("", emailed_token)
    client.post(reverse("blog:verify", args=[subscriber.verification_token]))
    subscriber.refresh_from_db()
    assert (subscriber.is_active, subscriber.verification_status) == (True, "verified")


@pytest.mark.parametrize("subscribe", [_form, _api])
def test_resubscribing_soon_without_a_working_link_waits_for_a_new_one(
    client, verification_mail, subscribe
):
    # Confirmed, then unsubscribed, within 10 minutes of the email: its link is used up, and
    # no new one may go out yet, so the address isn't subscribed without confirmation
    subscribe(client, "reader@example.com")
    subscriber = BlogSubscriber.objects.get(email="reader@example.com")
    subscriber.verify()
    subscriber.unsubscribe()

    again = subscribe(client, "reader@example.com")

    assert again.json() == {"success": True, "message": CHECK_INBOX}
    verification_mail.assert_called_once()
    subscriber.refresh_from_db()
    assert subscriber.is_active is False


# ---------------------------------------------------------------------------
# Longer limits, one mailbox however it is spelled, and what the email says
# ---------------------------------------------------------------------------


def test_one_visitor_address_may_subscribe_twenty_times_an_hour(
    client, verification_mail, monkeypatch
):
    clock = [FROZEN_NOW]
    monkeypatch.setattr("django_ratelimit.core.time", SimpleNamespace(time=lambda: clock[0]))
    answers = []
    for n in range(21):
        if n and n % 5 == 0:
            clock[0] += 60  # Past the 5-a-minute limit
        send = _form if n % 2 else _api
        answers.append(send(client, f"reader-{n}@example.com"))

    assert [answer.status_code for answer in answers] == [200] * 20 + [429]
    assert answers[-1]["Retry-After"] == "3600"
    assert answers[-1].json() == {
        "success": False,
        "error": "Too many requests. Please try again later.",
    }


def test_other_spellings_of_an_address_get_no_second_email(client, verification_mail):
    spellings = ["reader@gmail.com", "Reader+news@Gmail.com", "r.e.a.d.e.r@googlemail.com"]
    for n, email in enumerate(spellings):
        response = _form(client, email, visitor=f"203.0.113.{70 + n}")
        assert response.status_code == 200

    verification_mail.assert_called_once()


def test_an_address_gets_at_most_three_verification_emails_a_day(client, verification_mail):
    for n in range(4):
        _form(client, "reader@example.com", visitor=f"203.0.113.{80 + n}")
        _ten_minutes_pass()
        # Each earlier email is taken as not delivered, so the next request may send again
        BlogSubscriber.objects.filter(email="reader@example.com").update(verification_sent_at=None)

    assert verification_mail.call_count == 3


def test_the_store_sends_a_limited_number_of_verification_emails_an_hour(
    client, verification_mail, monkeypatch
):
    monkeypatch.setattr("blog.subscription_limits.VERIFICATION_EMAILS_PER_HOUR", 2)

    for n in range(3):
        _form(client, f"reader-{n}@example.com", visitor=f"203.0.113.{90 + n}")

    assert verification_mail.call_count == 2


def test_confirmation_email_does_not_carry_the_name_given_with_the_address(monkeypatch):
    from blog.tasks import send_blog_verification_email

    subscriber = BlogSubscriber.objects.create(
        email="reader@example.com", name="Claim your prize at prize.example"
    )
    sent = []
    monkeypatch.setattr(
        "email_system.services.email_sender.EmailSendingService.send_template_email",
        lambda **email: sent.append(email),
    )

    send_blog_verification_email(subscriber.pk)

    [email] = sent
    assert email["context"]["subscriber_name"] == "reader@example.com"
    assert "prize" not in json.dumps(email["context"])


# ---------------------------------------------------------------------------
# One answer, and no taking back an unsubscribed address without its confirmation
# ---------------------------------------------------------------------------


def _subscriber_in_state(email, state):
    if state == "new":
        return None
    subscriber = BlogSubscriber.objects.create(email=email)
    if state in ("verified", "unsubscribed"):
        subscriber.verify()
    if state == "unsubscribed":
        subscriber.unsubscribe()
    return subscriber


@pytest.mark.parametrize("double_opt_in", [True, False])
@pytest.mark.parametrize("subscribe", [_form, _api])
def test_the_answer_does_not_tell_whether_an_address_is_subscribed(
    client, verification_mail, subscribe, double_opt_in
):
    BlogSettings.objects.filter(pk=1).update(require_double_opt_in=double_opt_in)
    cache.delete("blog_settings")
    answers = []
    for n, state in enumerate(("new", "pending", "verified", "unsubscribed")):
        email = f"{state}@example.com"
        _subscriber_in_state(email, state)
        response = subscribe(client, email, visitor=f"203.0.113.{100 + n}")
        answers.append((response.status_code, response.json()))

    assert answers == [(200, {"success": True, "message": CHECK_INBOX})] * 4


@pytest.mark.parametrize("subscribe", [_form, _api])
def test_an_unsubscribed_address_comes_back_only_by_confirming_it(
    client, verification_mail, subscribe
):
    # Even when the store doesn't ask new subscribers to confirm
    BlogSettings.objects.filter(pk=1).update(require_double_opt_in=False)
    cache.delete("blog_settings")
    subscriber = _subscriber_in_state("left@example.com", "unsubscribed")

    subscribe(client, "left@example.com")

    subscriber.refresh_from_db()
    # Nothing changes until the emailed link is confirmed
    assert subscriber.is_active is False
    verification_mail.assert_called_once_with(subscriber.pk)

    client.post(reverse("blog:verify", args=[subscriber.verification_token]))
    subscriber.refresh_from_db()
    assert (subscriber.is_active, subscriber.verification_status) == (True, "verified")


def test_two_requests_at_once_cannot_both_take_the_last_email_of_the_hour(monkeypatch):
    import threading

    from django_redis.cache import RedisCache

    from blog import subscription_limits

    monkeypatch.setattr(subscription_limits, "VERIFICATION_EMAILS_PER_HOUR", 2)
    assert subscription_limits._claim_verification_email("first@example.com")

    # Both requests read the store's count (1 of 2) before either takes the last email
    both_have_read = threading.Barrier(2)
    real_get_many = RedisCache.get_many

    def get_many(self, keys, *args, **kwargs):
        found = real_get_many(self, keys, *args, **kwargs)
        if any(":store:" in key for key in keys):
            both_have_read.wait(timeout=10)
        return found

    monkeypatch.setattr(RedisCache, "get_many", get_many)
    claims = {}

    def claim(email):
        claims[email] = subscription_limits._claim_verification_email(email)

    racers = [
        threading.Thread(target=claim, args=(email,))
        for email in ("second@example.com", "third@example.com")
    ]
    for racer in racers:
        racer.start()
    for racer in racers:
        racer.join(timeout=20)

    won = [email for email, result in claims.items() if result]
    lost = [email for email, result in claims.items() if not result]
    assert len(claims) == 2
    assert len(won) == 1 and len(lost) == 1
    # The loser gave back what it took: its address may try again once the hour allows

    assert cache.get(f"blog:verification_mails:store:{timezone.now():%Y%m%d%H}") == 2
    [loser] = lost
    digest = subscription_limits.hashlib.sha256(loser.encode()).hexdigest()
    assert cache.get(f"blog:verification_mail:{digest}") is None


# ---------------------------------------------------------------------------
# Spellings of one mailbox, domains, and the store's daily limit
# ---------------------------------------------------------------------------

LOOK_ALIKES = [
    '"v\\\\ictim"@gmail.com',
    '"vi\\\\c\\\\tim"@gmail.com',
    '"victim"@gmail.com',
    "victim@gmａil.com",  # Fullwidth letter
    "victim@gm­ail.com",  # Soft hyphen
    "victim@gmail​.com",  # Zero-width space
]


@pytest.mark.parametrize("subscribe", [_form, _api])
@pytest.mark.parametrize("email", LOOK_ALIKES)
def test_quoted_and_look_alike_spellings_get_no_email_and_no_subscriber(
    client, verification_mail, subscribe, email
):
    response = subscribe(client, email)

    assert response.status_code in (200, 400)
    if response.status_code == 200:
        assert response.json() == {"success": True, "message": CHECK_INBOX}
    assert not BlogSubscriber.objects.exists()
    verification_mail.assert_not_called()


@pytest.mark.parametrize("subscribe", [_form, _api])
def test_other_spellings_stay_separate_subscribers_but_share_one_email_limit(
    client, verification_mail, subscribe
):
    subscribe(client, "reader@gmail.com", visitor="203.0.113.120")

    for n, spelling in enumerate(["r.e.a.d.e.r@gmail.com", "Reader+news@Gmail.com"]):
        subscribe(client, spelling, visitor=f"203.0.113.{121 + n}")

    assert sorted(BlogSubscriber.objects.values_list("email", flat=True)) == [
        "r.e.a.d.e.r@gmail.com",
        "reader+news@gmail.com",
        "reader@gmail.com",
    ]
    verification_mail.assert_called_once()


def test_a_plus_tag_address_is_not_the_subscriber_of_the_plain_address(client):
    plain = BlogSubscriber.objects.create(email="owner@example.com")

    assert BlogSubscriber.for_address("owner+news@example.com") is None
    assert BlogSubscriber.for_address("Owner@Example.com") == plain


@pytest.mark.parametrize(
    "email, domain",
    [
        ("a@example.org", "example.org"),
        ("a@mail.example.org", "example.org"),
        ("a@shop.example.co.uk", "example.co.uk"),
        ("a@school.id.au", "school.id.au"),
        ("a@one.k12.ca.us", "one.k12.ca.us"),
        ("a@two.k12.ca.us", "two.k12.ca.us"),
        ("a@mail.example.de", "example.de"),
    ],
)
def test_mail_domain_groups_by_organisation_and_never_merges_unknown_suffixes(email, domain):
    from blog.subscription_limits import mail_domain

    assert mail_domain(email) == domain


def test_one_domain_gets_a_limited_number_of_emails_whatever_the_names(
    client, verification_mail, monkeypatch
):
    monkeypatch.setattr("blog.subscription_limits.VERIFICATION_EMAILS_PER_DOMAIN_PER_HOUR", 2)
    names = ["anna@example.org", "ben@mail.example.org", "cara@example.org"]

    for n, email in enumerate(names):
        _form(client, email, visitor=f"203.0.113.{130 + n}")

    assert verification_mail.call_count == 2


def test_free_mail_addresses_are_not_limited_as_one_domain(client, verification_mail, monkeypatch):
    monkeypatch.setattr("blog.subscription_limits.VERIFICATION_EMAILS_PER_DOMAIN_PER_HOUR", 2)

    for n, email in enumerate(["anna@gmail.com", "ben@gmail.com", "cara@gmail.com"]):
        _form(client, email, visitor=f"203.0.113.{140 + n}")

    assert verification_mail.call_count == 3


def test_the_store_sends_no_more_than_its_daily_emails_and_tells_the_owner_once(
    client, verification_mail, monkeypatch
):
    monkeypatch.setattr("blog.subscription_limits.VERIFICATION_EMAILS_PER_DAY", 2)
    notices = []
    monkeypatch.setattr("blog.tasks.notify_verification_email_limit_reached.delay", notices.append)

    for n in range(4):
        _form(client, f"reader{n}@gmail.com", visitor=f"203.0.113.{150 + n}")

    assert verification_mail.call_count == 2
    assert notices == [2]


def test_owner_is_emailed_when_the_daily_email_limit_is_reached(monkeypatch):
    from blog.tasks import notify_verification_email_limit_reached
    from core.models import SiteSettings

    SiteSettings.objects.filter(pk=1).update(admin_email="owner@example.com")
    sent = []
    monkeypatch.setattr(
        "email_system.services.email_sender.EmailSendingService.send_immediate",
        lambda **email: sent.append(email) or {"success": True},
    )

    notify_verification_email_limit_reached(500)

    [email] = sent
    assert email["to_email"] == "owner@example.com"
    assert "500" in email["text_body"]


def test_existing_subscribers_get_the_mailbox_their_address_reaches():
    import importlib

    from django.apps import apps

    migration = importlib.import_module("blog.migrations.0005_blogsubscriber_canonical_email")
    subscriber = BlogSubscriber.objects.create(email="V.I.C.T.I.M+blog@GoogleMail.com")
    BlogSubscriber.objects.filter(pk=subscriber.pk).update(canonical_email="")

    migration.fill_canonical_emails(apps, None)

    subscriber.refresh_from_db()
    assert subscriber.canonical_email == "victim@gmail.com"

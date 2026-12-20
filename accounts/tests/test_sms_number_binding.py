"""
An SMS code verifies only the number it was sent to, and the code really goes out.

A customer proves they hold a phone by entering the code texted to it. The code is kept
with that number, so it can't verify any other, and texts then go only to the number that
was verified. Sending is limited per account and per number.

The code goes out through the store's SMS provider. Only Twilio's HTTP API is faked here
(at the HTTP adapter), so the store's sending service, ``_get_provider``, the Twilio provider
class and the Twilio library all run as they do in a store.
"""

import importlib
import json
import re
from datetime import timedelta
from types import SimpleNamespace
from urllib.parse import parse_qsl, urlsplit

import pytest
import requests
from django.apps import apps
from django.contrib import admin
from django.contrib.sites.models import Site
from django.core.cache import cache
from django.test import RequestFactory
from django.urls import reverse
from django.utils import timezone
from requests.adapters import HTTPAdapter
from rest_framework.test import APIClient

from accounts.models import CommunicationPreference, CustomerProfile
from accounts.services.sms_verification_service import SMSVerificationService, code_digest
from core.models import SiteSettings
from shipping.models import ShippingCountry
from sms_system.models import SMSOutbox, SMSProviderAccount, SMSTemplate
from sms_system.providers.twilio_sms import TwilioSMSProvider
from sms_system.services.sms_sender import SMSSendingService
from tests.factories import UserFactory

pytestmark = [pytest.mark.django_db, pytest.mark.sms_verification]

# Numbers in the 555-01xx range, which is set aside for fiction
NUMBER = "+12025550101"
NUMBER_WRITTEN_OTHERWISE = "+1 (202) 555-0101"
OTHER_NUMBER = "+12025550102"
STORE_NUMBER = "+12025550100"

SEND_FAILED = "We couldn't send the code. Please check the number and try again later."
TEMPLATE = "Your verification code is {code}. It expires in {expiry_minutes} minutes."


@pytest.fixture(autouse=True)
def _no_codes_counted_yet():
    """Each test starts with no codes counted against any account or number."""
    cache.clear()
    yield
    cache.clear()


class FakeTwilioAPI:
    """Twilio's REST API, as the HTTP library sees it. Other hosts go where they went before."""

    def __init__(self, previous_send):
        self.previous_send = previous_send
        self.messages = []
        self.refuse_with = None  # An HTTP status to answer with instead of taking the message
        self.fail_with = None  # An exception to raise, as a connection that drops would

    def send(self, adapter, request, *args, **kwargs):
        if urlsplit(request.url).hostname != "api.twilio.com":
            return self.previous_send(adapter, request, *args, **kwargs)
        if self.fail_with:
            raise self.fail_with

        response = requests.Response()
        response.request = request
        response.url = request.url
        response.encoding = "utf-8"
        response.headers["Content-Type"] = "application/json"
        if self.refuse_with:
            response.status_code = self.refuse_with
            response._content = json.dumps(
                {"code": 20003, "message": "Authenticate: credentials rejected", "status": 401}
            ).encode()
            return response

        body = request.body.decode() if isinstance(request.body, bytes) else request.body
        message = dict(parse_qsl(body))
        self.messages.append({"url": request.url, **message})
        response.status_code = 201
        response._content = json.dumps(
            {
                "sid": f"SM{len(self.messages):032d}",
                "status": "queued",
                "to": message.get("To"),
                "from": message.get("From"),
                "body": message.get("Body"),
            }
        ).encode()
        return response

    def codes_sent_to(self, number):
        return [
            re.search(r"\b(\d{6})\b", message["Body"]).group(1)
            for message in self.messages
            if message["To"] == number
        ]


@pytest.fixture
def twilio(monkeypatch):
    """The store's default SMS account on Twilio, with Twilio's API faked at the HTTP layer."""
    Site.objects.get_or_create(pk=1, defaults={"domain": "testserver", "name": "Test Store"})
    account = SMSProviderAccount(
        site_id=1,
        provider_key="twilio",
        display_name="Twilio",
        is_default_sms=True,
        is_active=True,
    )
    account.set_credentials(
        {"account_sid": "AC" + "0" * 32, "auth_token": "test-token", "from_number": STORE_NUMBER}
    )
    account.save()
    SMSTemplate.objects.update_or_create(
        template_type="verification_code",
        defaults={"name": "Verification code", "message": TEMPLATE, "is_active": True},
    )
    SiteSettings.objects.filter(pk=1).update(
        require_sms_verification=True, sms_verification_enabled=True
    )

    # Providers are installed as components, which a test run doesn't have. The Twilio class
    # in the tree speaks the same API.
    monkeypatch.setattr(
        "sms_system.providers.get_provider_class",
        lambda key: TwilioSMSProvider if key == "twilio" else None,
    )
    monkeypatch.setattr("core.sandbox.sms_guard.is_sandbox_mode", lambda *a, **k: False)

    api = FakeTwilioAPI(HTTPAdapter.send)
    monkeypatch.setattr(
        HTTPAdapter, "send", lambda adapter, request, *a, **k: api.send(adapter, request, *a, **k)
    )
    return api


def _customer(phone=""):
    user = UserFactory()
    CustomerProfile.objects.update_or_create(user=user, defaults={"phone": phone})
    CommunicationPreference.get_or_create_for_user(user)
    return user


def _prefs(user):
    return CommunicationPreference.objects.get(user=user)


def _code_on_record(user, number, code="123456", sent_minutes_ago=0):
    """A code as the store keeps it after texting it to ``number``."""
    prefs = _prefs(user)
    prefs.sms_verification_code = code_digest(code, user.pk, number)
    prefs.sms_verification_phone = number
    prefs.sms_verification_sent_at = timezone.now() - timedelta(minutes=sent_minutes_ago)
    prefs.sms_verification_attempts = 0
    prefs.save()


def _verified_customer(number=NUMBER, profile_phone=None):
    """A customer who verified ``number`` and takes transactional texts."""
    user = _customer(phone=number if profile_phone is None else profile_phone)
    prefs = _prefs(user)
    prefs.sms_enabled = True
    prefs.sms_transactional = True
    prefs.sms_verified = True
    prefs.sms_verified_at = timezone.now()
    prefs.sms_verified_phone = number
    prefs.save()
    return user


def _ten_minutes_pass():
    """End the ten-minute send window, as if ten minutes had gone by; the daily one stays."""
    cache.delete_pattern("sms_verification_sends:*:600")


# ---------------------------------------------------------------------------
# The code goes out
# ---------------------------------------------------------------------------


def test_sms_verification_code_is_actually_sent_through_the_provider(twilio):
    user = _customer()

    result = SMSVerificationService.send_verification_code(user, NUMBER_WRITTEN_OTHERWISE)

    assert result["success"] is True, result
    assert result["phone_last_4"] == "0101"
    [message] = twilio.messages
    assert message["url"].endswith("/Messages.json")
    assert message["To"] == NUMBER
    assert message["From"] == STORE_NUMBER
    [code] = twilio.codes_sent_to(NUMBER)
    assert re.fullmatch(r"\d{6}", code)
    # The store keeps only a keyed hash of the code
    assert _prefs(user).sms_verification_code == code_digest(code, user.pk, NUMBER)
    assert message["Body"] == f"Your verification code is {code}. It expires in 15 minutes."
    assert SMSOutbox.objects.get(phone=NUMBER).status == "sent"


def test_the_code_is_kept_only_where_the_customer_reads_it(twilio):
    user = _customer()

    SMSVerificationService.send_verification_code(user, NUMBER)

    [code] = twilio.codes_sent_to(NUMBER)
    outbox = SMSOutbox.objects.get(phone=NUMBER)
    assert code not in outbox.message
    assert outbox.message == "Your verification code is ••••••. It expires in 15 minutes."
    assert outbox.template.template_type == "verification_code"
    assert code not in _prefs(user).sms_verification_code
    # The code still verifies the number
    assert SMSVerificationService.verify_code(user, code, NUMBER)["success"] is True


def test_a_stored_code_is_no_use_for_another_account_or_number():
    owner = _customer()
    _code_on_record(owner, NUMBER, code="482913")
    stored = _prefs(owner).sms_verification_code
    other = _customer()
    _code_on_record(other, NUMBER, code="000000")
    CommunicationPreference.objects.filter(user=other).update(sms_verification_code=stored)

    assert stored != code_digest("482913", owner.pk, OTHER_NUMBER)
    assert SMSVerificationService.verify_code(other, "482913", NUMBER)["success"] is False
    assert SMSVerificationService.verify_code(owner, "482913", NUMBER)["success"] is True


def test_a_sandbox_store_keeps_the_code_out_of_its_outbox_too(twilio, monkeypatch):
    monkeypatch.setattr("core.sandbox.sms_guard.is_sandbox_mode", lambda *a, **k: True)
    user = _customer()

    SMSVerificationService.send_verification_code(user, NUMBER)

    outbox = SMSOutbox.objects.get(phone=NUMBER)
    assert outbox.status == "sandbox_logged"
    assert outbox.message == "[SANDBOX] Your verification code is ••••••. It expires in 15 minutes."


def test_the_template_every_store_gets_is_what_the_customer_receives(twilio):
    SMSTemplate.objects.filter(template_type="verification_code").delete()
    importlib.import_module(
        "sms_system.migrations.0003_default_verification_code_template"
    ).add_verification_code_template(apps, None)
    user = _customer()

    assert SMSVerificationService.send_verification_code(user, NUMBER)["success"] is True

    [message] = twilio.messages
    [code] = twilio.codes_sent_to(NUMBER)
    assert message["Body"] == (
        f"Your verification code is {code}. It expires in 15 minutes. Don't share it with anyone."
    )


def test_verification_code_goes_out_while_the_customers_sms_is_switched_off(twilio):
    # Verifying the number is how a customer switches SMS on, so their SMS settings and the
    # unverified number can't stop the code
    user = _customer(phone=NUMBER)
    CommunicationPreference.objects.filter(user=user).update(sms_enabled=False, sms_verified=False)

    result = SMSVerificationService.send_verification_code(user, NUMBER)

    assert result["success"] is True, result
    [code] = twilio.codes_sent_to(NUMBER)
    assert _prefs(user).sms_verification_code == code_digest(code, user.pk, NUMBER)


def test_provider_error_text_is_not_shown_to_the_customer(twilio):
    twilio.refuse_with = 401
    user = _customer()

    result = SMSVerificationService.send_verification_code(user, NUMBER)

    assert result == {"success": False, "error": SEND_FAILED}
    assert twilio.messages == []
    assert SMSOutbox.objects.get(phone=NUMBER).status == "failed"


def test_a_code_is_not_sent_to_something_that_is_not_a_phone_number(twilio):
    user = _customer()

    result = SMSVerificationService.send_verification_code(user, "call me maybe")

    assert result == {"success": False, "error": "Please enter a valid phone number."}
    assert twilio.messages == []
    assert _prefs(user).sms_verification_code == ""


# ---------------------------------------------------------------------------
# The code is bound to its number
# ---------------------------------------------------------------------------


def test_sms_code_sent_to_one_number_does_not_verify_another(twilio):
    user = _customer()
    assert SMSVerificationService.send_verification_code(user, NUMBER)["success"] is True
    [code] = twilio.codes_sent_to(NUMBER)

    refused = SMSVerificationService.verify_code(user, code, OTHER_NUMBER)

    assert refused["success"] is False
    assert "different number" in refused["error"]
    prefs = _prefs(user)
    assert prefs.sms_verified is False
    assert user.profile.phone == ""

    accepted = SMSVerificationService.verify_code(user, code, NUMBER_WRITTEN_OTHERWISE)

    assert accepted["success"] is True, accepted
    prefs = _prefs(user)
    assert prefs.sms_verified is True
    assert prefs.sms_verified_phone == NUMBER
    assert CustomerProfile.objects.get(user=user).phone == NUMBER


def test_code_on_record_verifies_only_the_number_it_went_to():
    user = _customer(phone="")
    _code_on_record(user, NUMBER, code="482913")

    result = SMSVerificationService.verify_code(user, "482913", OTHER_NUMBER)

    assert result["success"] is False
    prefs = _prefs(user)
    assert prefs.sms_verified is False
    # Still there for the number it went to
    assert prefs.sms_verification_code == code_digest("482913", user.pk, NUMBER)
    assert CustomerProfile.objects.get(user=user).phone == ""


def test_attempts_with_another_number_count_towards_the_attempt_limit():
    user = _customer()
    _code_on_record(user, NUMBER, code="482913")

    for _ in range(SMSVerificationService.MAX_ATTEMPTS):
        assert SMSVerificationService.verify_code(user, "482913", OTHER_NUMBER)["success"] is False

    result = SMSVerificationService.verify_code(user, "482913", NUMBER)

    assert result["success"] is False
    assert "Too many failed attempts" in result["error"]
    assert _prefs(user).sms_verified is False


def test_five_wrong_codes_lock_the_code_even_for_the_right_number():
    user = _customer()
    _code_on_record(user, NUMBER, code="482913")

    for wrong in ("000000", "111111", "222222", "333333", "444444"):
        assert SMSVerificationService.verify_code(user, wrong, NUMBER)["success"] is False

    result = SMSVerificationService.verify_code(user, "482913", NUMBER)

    assert result["success"] is False
    assert "Too many failed attempts" in result["error"]
    assert _prefs(user).sms_verified is False


def test_code_expires_after_fifteen_minutes():
    user = _customer()
    _code_on_record(user, NUMBER, code="482913", sent_minutes_ago=16)

    result = SMSVerificationService.verify_code(user, "482913", NUMBER)

    assert result["success"] is False
    assert "expired" in result["error"]
    assert _prefs(user).sms_verified is False


def test_code_still_works_just_before_it_expires():
    user = _customer()
    _code_on_record(user, NUMBER, code="482913", sent_minutes_ago=14)

    assert SMSVerificationService.verify_code(user, "482913", NUMBER)["success"] is True
    assert _prefs(user).sms_verified_phone == NUMBER


# ---------------------------------------------------------------------------
# How many codes go out
# ---------------------------------------------------------------------------


def test_an_account_gets_at_most_three_codes_in_ten_minutes(twilio):
    user = _customer()
    for number in ("+12025550111", "+12025550112", "+12025550113"):
        assert SMSVerificationService.send_verification_code(user, number)["success"] is True

    result = SMSVerificationService.send_verification_code(user, "+12025550114")

    assert result["success"] is False
    assert result["error"].startswith("Too many codes requested. Please wait")
    assert 0 < result["cooldown_seconds"] <= 600
    assert len(twilio.messages) == 3


def test_a_number_gets_at_most_three_codes_in_ten_minutes_whoever_asks(twilio):
    for _ in range(3):
        assert SMSVerificationService.send_verification_code(_customer(), NUMBER)["success"]

    result = SMSVerificationService.send_verification_code(_customer(), NUMBER_WRITTEN_OTHERWISE)

    assert result["success"] is False
    assert result["error"].startswith("Too many codes requested")
    assert len(twilio.codes_sent_to(NUMBER)) == 3


def test_an_account_gets_at_most_ten_codes_a_day(twilio):
    user = _customer()
    for n in range(10):
        if n and n % 3 == 0:
            _ten_minutes_pass()
        result = SMSVerificationService.send_verification_code(user, f"+120255501{20 + n}")
        assert result["success"] is True, (n, result)
    _ten_minutes_pass()

    result = SMSVerificationService.send_verification_code(user, "+12025550199")

    assert result["success"] is False
    assert result["error"] == "Too many codes requested. Please try again in 24 hours."
    assert len(twilio.messages) == 10


def test_refused_resend_leaves_the_earlier_code_working(twilio):
    user = _customer()
    for _ in range(3):
        assert SMSVerificationService.resend_code(user, NUMBER)["success"] is True
    latest = twilio.codes_sent_to(NUMBER)[-1]

    refused = SMSVerificationService.resend_code(user, NUMBER)

    assert refused["success"] is False
    assert _prefs(user).sms_verification_code == code_digest(latest, user.pk, NUMBER)
    assert SMSVerificationService.verify_code(user, latest, NUMBER)["success"] is True


def test_code_the_provider_refused_leaves_the_earlier_code_working(twilio):
    user = _customer()
    assert SMSVerificationService.send_verification_code(user, NUMBER)["success"] is True
    [earlier] = twilio.codes_sent_to(NUMBER)
    twilio.refuse_with = 401

    failed = SMSVerificationService.resend_code(user, NUMBER)

    assert failed == {"success": False, "error": SEND_FAILED}
    assert _prefs(user).sms_verification_code == code_digest(earlier, user.pk, NUMBER)
    assert SMSVerificationService.verify_code(user, earlier, NUMBER)["success"] is True


def test_codes_the_provider_refused_do_not_use_up_the_customers_codes(twilio):
    user = _customer()
    twilio.refuse_with = 503
    for _ in range(3):
        assert SMSVerificationService.send_verification_code(user, NUMBER)["success"] is False

    twilio.refuse_with = None
    for _ in range(3):
        result = SMSVerificationService.send_verification_code(user, NUMBER)
        assert result["success"] is True, result

    assert len(twilio.codes_sent_to(NUMBER)) == 3


def test_a_code_that_may_have_gone_out_still_counts(twilio):
    # The connection drops after the request went: Twilio may have sent, and billed, the text
    user = _customer()
    twilio.fail_with = requests.exceptions.ReadTimeout("no answer")
    for _ in range(3):
        result = SMSVerificationService.send_verification_code(user, NUMBER)
        assert result == {"success": False, "error": SEND_FAILED}
    twilio.fail_with = None

    refused = SMSVerificationService.send_verification_code(user, NUMBER)

    assert refused["error"].startswith("Too many codes requested")
    assert twilio.messages == []


def test_a_text_that_may_have_gone_out_counts_towards_the_daily_limit(twilio, settings):
    settings.SMS_DAILY_LIMIT = 1
    twilio.fail_with = requests.exceptions.ReadTimeout("no answer")
    assert SMSSendingService().send_sms(NUMBER, "Your receipt")["success"] is False
    twilio.fail_with = None

    skipped = SMSSendingService().send_sms(NUMBER, "Your receipt")

    assert skipped["reason"] == "daily_limit_reached"


@pytest.mark.parametrize(
    "failure, refused",
    [
        ("answered_no", True),  # Twilio answered with an error: no message
        ("timed_out", False),  # The request went and no answer came: maybe sent
        ("before_sending", True),  # Never sent
    ],
)
def test_the_provider_says_when_a_text_certainly_did_not_go_out(twilio, failure, refused):
    account = SMSProviderAccount.objects.get(is_default_sms=True)
    provider = TwilioSMSProvider(account)
    number = NUMBER
    if failure == "answered_no":
        twilio.refuse_with = 400
    elif failure == "timed_out":
        twilio.fail_with = requests.exceptions.ReadTimeout("no answer")
    else:
        number = "not a number"

    result = provider.send_sms(number, "Hello")

    assert result["success"] is False
    assert result["refused"] is refused


def test_a_failing_provider_is_not_asked_again_and_again(twilio):
    user = _customer()
    twilio.refuse_with = 503
    for _ in range(10):
        assert SMSVerificationService.send_verification_code(user, NUMBER)["success"] is False
    asked = SMSOutbox.objects.filter(phone=NUMBER).count()

    result = SMSVerificationService.send_verification_code(user, NUMBER)

    assert result["success"] is False
    assert result["error"] == SEND_FAILED
    assert 0 < result["cooldown_seconds"] <= 600
    assert SMSOutbox.objects.filter(phone=NUMBER).count() == asked == 10


def test_signed_in_customer_is_limited_at_the_send_endpoint(twilio):
    user = _customer()
    client = APIClient()
    client.force_authenticate(user=user)
    url = reverse("accounts_api:sms_send_verification")

    answers = [client.post(url, {"phone_number": NUMBER}, format="json") for _ in range(4)]

    assert [answer.status_code for answer in answers] == [200, 200, 200, 400]
    assert answers[-1].json()["error"].startswith("Too many codes requested")
    assert len(twilio.messages) == 3


# ---------------------------------------------------------------------------
# Texts the store pays for: switched on, mobile numbers, its countries, a daily limit
# ---------------------------------------------------------------------------

UK_MOBILE = "+447400123456"


def test_sms_verification_is_off_until_the_store_turns_it_on(twilio):
    SiteSettings.objects.filter(pk=1).update(sms_verification_enabled=False)

    result = SMSVerificationService.send_verification_code(_customer(), NUMBER)

    assert result == {
        "success": False,
        "error": "Phone verification by SMS isn't available in this store.",
    }
    assert twilio.messages == []


def test_new_stores_have_sms_verification_off():
    assert SiteSettings._meta.get_field("sms_verification_enabled").default is False


@pytest.mark.parametrize(
    "number",
    [
        "+19005551234",  # premium rate
        "+18005551234",  # toll free
        "+12025551",  # not a whole number
    ],
)
def test_codes_go_only_to_real_mobile_numbers(twilio, number):
    result = SMSVerificationService.send_verification_code(_customer(), number)

    assert result["success"] is False
    assert result["error"] in (
        "Please enter a mobile phone number.",
        "Please enter a valid phone number.",
    )
    assert twilio.messages == []


def test_codes_go_only_to_the_stores_own_country_unless_the_store_lists_more(twilio):
    # Shipping to a country doesn't open it: a "rest of the world" zone would open them all
    SiteSettings.objects.filter(pk=1).update(country="US")
    ShippingCountry.objects.create(site_id=1, country_code="GB", is_active=True)
    user = _customer()

    refused = SMSVerificationService.send_verification_code(user, UK_MOBILE)
    assert refused == {
        "success": False,
        "error": "We can't send codes to phone numbers in this country.",
    }

    SiteSettings.objects.filter(pk=1).update(sms_verification_countries="US, GB")
    sent = SMSVerificationService.send_verification_code(user, UK_MOBILE)

    assert sent["success"] is True, sent
    assert [message["To"] for message in twilio.messages] == [UK_MOBILE]


def test_the_stores_own_list_of_countries_replaces_the_default(twilio):
    SiteSettings.objects.filter(pk=1).update(country="US", sms_verification_countries="gb")

    us = SMSVerificationService.send_verification_code(_customer(), NUMBER)
    uk = SMSVerificationService.send_verification_code(_customer(), UK_MOBILE)

    assert us["error"] == "We can't send codes to phone numbers in this country."
    assert uk["success"] is True, uk


def test_the_store_sends_no_more_than_its_daily_limit_and_tells_the_owner_once(twilio, monkeypatch):
    SiteSettings.objects.filter(pk=1).update(sms_verification_daily_limit=2)
    notices = []
    monkeypatch.setattr(
        "accounts.tasks.notify_sms_verification_limit_reached.delay", notices.append
    )
    numbers = ["+12025550131", "+12025550132", "+12025550133", "+12025550134"]

    results = [SMSVerificationService.send_verification_code(_customer(), n) for n in numbers]

    assert [result["success"] for result in results] == [True, True, False, False]
    assert results[2]["error"] == "We can't send more codes today. Please try again tomorrow."
    assert 0 < results[2]["cooldown_seconds"] <= 24 * 60 * 60
    assert len(twilio.messages) == 2
    assert notices == [2]


def test_codes_the_provider_refused_do_not_count_towards_the_daily_limit(twilio):
    SiteSettings.objects.filter(pk=1).update(sms_verification_daily_limit=1)
    twilio.refuse_with = 503
    assert SMSVerificationService.send_verification_code(_customer(), NUMBER)["success"] is False
    twilio.refuse_with = None

    assert SMSVerificationService.send_verification_code(_customer(), OTHER_NUMBER)["success"]


def test_owner_is_emailed_when_the_daily_limit_is_reached(monkeypatch):
    from accounts.tasks import notify_sms_verification_limit_reached

    SiteSettings.objects.filter(pk=1).update(admin_email="owner@example.com")
    sent = []
    monkeypatch.setattr(
        "email_system.services.email_sender.EmailSendingService.send_immediate",
        lambda **email: sent.append(email) or {"success": True},
    )

    notify_sms_verification_limit_reached(100)

    [email] = sent
    assert email["to_email"] == "owner@example.com"
    assert "100" in email["text_body"]


def _send_from(visitor, user, number):
    client = APIClient()
    client.force_authenticate(user=user)
    return client.post(
        reverse("accounts_api:sms_send_verification"),
        {"phone_number": number},
        format="json",
        REMOTE_ADDR=visitor,
    )


def test_one_visitor_address_gets_five_codes_an_hour_across_accounts(twilio):
    answers = [_send_from("203.0.113.50", _customer(), f"+120255501{40 + n}") for n in range(6)]

    assert [answer.status_code for answer in answers] == [200] * 5 + [429]
    assert answers[-1]["Retry-After"] == "3600"
    assert len(twilio.messages) == 5

    # Resending counts with sending
    client = APIClient()
    client.force_authenticate(user=_customer())
    resend = client.post(
        reverse("accounts_api:sms_resend"),
        {"phone_number": "+12025550149"},
        format="json",
        REMOTE_ADDR="203.0.113.50",
    )
    assert resend.status_code == 429


def test_one_ipv6_site_gets_twenty_code_requests_a_day_across_its_addresses(twilio):
    # 21 accounts in one /48, each from its own /64, each to its own number
    answers = [
        _send_from(f"2001:db8:7:{n:x}::1", _customer(), f"+12025551{n:03d}") for n in range(21)
    ]

    assert [answer.status_code for answer in answers] == [200] * 20 + [429]


def test_one_account_makes_at_most_ten_code_requests_an_hour(twilio):
    user = _customer()

    answers = [_send_from(f"203.0.113.{60 + n}", user, NUMBER) for n in range(11)]

    assert answers[-1].status_code == 429
    assert all(answer.status_code != 429 for answer in answers[:10])


# ---------------------------------------------------------------------------
# Every text the store sends: real mobile numbers, and a daily limit per channel
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("number", ["+19005551234", "+18005551234", UK_MOBILE])
def test_no_text_goes_to_a_number_the_store_doesnt_send_to_whatever_sends_it(twilio, number):
    # A receipt, for example: no message type, no customer
    skipped = SMSSendingService().send_sms(number, "Your receipt: https://example.com/r/1")

    assert skipped["success"] is False
    assert skipped["reason"] == "number_not_textable"
    assert SMSOutbox.objects.get(phone=number).status == "skipped"
    assert twilio.messages == []


def test_a_receipt_goes_to_a_normal_mobile_number(twilio):
    sent = SMSSendingService().send_sms(NUMBER, "Your receipt: https://example.com/r/1")

    assert sent["success"] is True, sent
    assert [message["To"] for message in twilio.messages] == [NUMBER]


def test_the_store_sends_no_more_than_its_daily_texts(twilio, settings):
    settings.SMS_DAILY_LIMIT = 2
    numbers = ["+12025550161", "+12025550162", "+12025550163"]

    results = [SMSSendingService().send_sms(number, "Your receipt") for number in numbers]

    assert [result["success"] for result in results] == [True, True, False]
    assert results[2]["reason"] == "daily_limit_reached"
    assert len(twilio.messages) == 2


def test_texts_the_provider_refused_dont_count_towards_the_daily_limit(twilio, settings):
    settings.SMS_DAILY_LIMIT = 1
    twilio.refuse_with = 503
    assert SMSSendingService().send_sms(NUMBER, "Your receipt")["success"] is False
    twilio.refuse_with = None

    assert SMSSendingService().send_sms(NUMBER, "Your receipt")["success"] is True


def test_no_whatsapp_message_goes_to_a_premium_rate_number(twilio):
    account = SMSProviderAccount.objects.get(is_default_sms=True)
    account.is_default_whatsapp = True
    account.save()

    skipped = SMSSendingService().send_whatsapp(
        "+19005551234", "pos_receipt", {"1": "Store", "2": "1001"}
    )

    assert skipped["reason"] == "number_not_textable"
    assert twilio.messages == []


# ---------------------------------------------------------------------------
# Texts go only to the verified number
# ---------------------------------------------------------------------------


def test_texts_go_only_to_the_verified_number(twilio):
    user = _verified_customer(NUMBER)
    sender = SMSSendingService()

    sent = sender.send_sms(NUMBER, "Your order has shipped", message_type="order_shipped")
    assert sent["success"] is True, sent

    CustomerProfile.objects.filter(user=user).update(phone=OTHER_NUMBER)
    skipped = sender.send_sms(OTHER_NUMBER, "Your order has shipped", message_type="order_shipped")

    assert skipped["success"] is False
    assert skipped.get("reason") == "user_preference_disabled"
    assert [message["To"] for message in twilio.messages] == [NUMBER]


def test_verified_number_written_differently_still_gets_texts(twilio):
    _verified_customer(NUMBER, profile_phone=NUMBER_WRITTEN_OTHERWISE)

    sent = SMSSendingService().send_sms(
        NUMBER_WRITTEN_OTHERWISE, "Your order has shipped", message_type="order_shipped"
    )

    assert sent["success"] is True, sent
    assert [message["To"] for message in twilio.messages] == [NUMBER]


@pytest.mark.parametrize("profile_phone", [NUMBER_WRITTEN_OTHERWISE, "(202) 555-0101"])
def test_customer_is_found_however_their_number_is_written(twilio, profile_phone):
    # The store is in the US, so a number without a country code is a US number
    SiteSettings.objects.filter(pk=1).update(country="US")
    user = _customer(phone=profile_phone)
    CommunicationPreference.objects.filter(user=user).update(sms_enabled=False)

    skipped = SMSSendingService().send_sms(
        NUMBER, "Your order has shipped", message_type="order_shipped"
    )

    assert skipped["success"] is False
    assert skipped.get("reason") == "user_preference_disabled"
    assert twilio.messages == []


@pytest.mark.parametrize(
    "profile_phone", ["+12025550101x123", "202-555-0101 ext 123", "(202) 555-0101 #123"]
)
@pytest.mark.parametrize("texted_at", [NUMBER, "profile"])
def test_customer_with_an_extension_on_their_number_is_found(twilio, profile_phone, texted_at):
    # An extension is no part of where a text goes; the customer's opt-out still applies
    SiteSettings.objects.filter(pk=1).update(country="US")
    user = _customer(phone=profile_phone)
    CommunicationPreference.objects.filter(user=user).update(sms_enabled=False)
    to = profile_phone if texted_at == "profile" else texted_at

    skipped = SMSSendingService().send_sms(
        to, "Your order has shipped", message_type="order_shipped"
    )

    assert skipped["success"] is False
    assert skipped.get("reason") == "user_preference_disabled"
    assert twilio.messages == []


def test_customer_is_found_by_exactly_the_text_on_their_profile(twilio):
    # Even a number the store can't read is the customer's when it is exactly what they gave
    user = _customer(phone="ask at reception")
    CommunicationPreference.objects.filter(user=user).update(sms_enabled=False)

    skipped = SMSSendingService().send_sms(
        "ask at reception", "Your order has shipped", message_type="order_shipped"
    )

    assert skipped.get("reason") == "user_preference_disabled"
    assert twilio.messages == []


def test_a_shared_number_gets_no_text_if_any_of_its_customers_said_no(twilio):
    _verified_customer(NUMBER)
    opted_out = _customer(phone=NUMBER)
    CommunicationPreference.objects.filter(user=opted_out).update(sms_enabled=False)

    skipped = SMSSendingService().send_sms(
        NUMBER, "Your order has shipped", message_type="order_shipped"
    )

    assert skipped.get("reason") == "user_preference_disabled"
    assert twilio.messages == []


def test_a_caller_who_knows_the_customer_has_their_preferences_checked(twilio):
    verified = _verified_customer(NUMBER)
    opted_out = _customer(phone="")
    CommunicationPreference.objects.filter(user=opted_out).update(sms_enabled=False)
    sender = SMSSendingService()

    sent = sender.send_sms(
        NUMBER, "Your order has shipped", message_type="order_shipped", user=verified
    )
    skipped = sender.send_sms(
        OTHER_NUMBER, "Your order has shipped", message_type="order_shipped", user=opted_out
    )

    assert sent["success"] is True, sent
    assert skipped.get("reason") == "user_preference_disabled"
    assert [message["To"] for message in twilio.messages] == [NUMBER]


def test_no_text_goes_out_when_the_preferences_cant_be_read(twilio, monkeypatch):
    def lookup_fails(phone):
        raise RuntimeError("database unavailable")

    monkeypatch.setattr("sms_system.services.sms_sender.customer_profiles_for", lookup_fails)

    skipped = SMSSendingService().send_sms(
        NUMBER, "Your order has shipped", message_type="order_shipped"
    )

    assert skipped["success"] is False
    assert skipped.get("reason") == "preference_check_failed"
    assert twilio.messages == []


def test_number_no_customer_has_is_texted_as_a_guest(twilio):
    _customer(phone=OTHER_NUMBER)

    sent = SMSSendingService().send_sms(
        NUMBER, "Your order has shipped", message_type="order_shipped"
    )

    assert sent["success"] is True, sent
    assert [message["To"] for message in twilio.messages] == [NUMBER]


def test_without_any_number_nothing_is_verified():
    user = _customer(phone="")
    prefs = _prefs(user)
    prefs.sms_enabled = True
    prefs.sms_transactional = True
    prefs.sms_verified = True
    prefs.sms_verified_phone = ""
    prefs.save()

    assert prefs.sms_number_is_verified() is False
    assert prefs.sms_number_is_verified("") is False
    assert prefs.should_send_sms("order_shipped") is False


# ---------------------------------------------------------------------------
# Staff, the consent record and the upgrade
# ---------------------------------------------------------------------------


def _save_in_admin(prefs, changed):
    model_admin = admin.site._registry[CommunicationPreference]
    request = RequestFactory().post("/")
    request.user = UserFactory(is_staff=True, is_superuser=True)
    model_admin.save_model(request, prefs, SimpleNamespace(changed_data=changed), change=True)
    return _prefs(prefs.user)


def test_staff_ticking_sms_verified_vouches_for_the_number_on_the_profile():
    user = _customer(phone=NUMBER)
    prefs = _prefs(user)
    prefs.sms_verified = True

    saved = _save_in_admin(prefs, ["sms_verified"])

    assert saved.sms_verified_phone == NUMBER
    assert saved.sms_current_number_is_verified() is True


def test_staff_unticking_sms_verified_forgets_the_number():
    user = _verified_customer(NUMBER)
    prefs = _prefs(user)
    prefs.sms_verified = False

    saved = _save_in_admin(prefs, ["sms_verified"])

    assert saved.sms_verified_phone == ""


def test_other_admin_changes_leave_the_verified_number_alone():
    user = _verified_customer(NUMBER)
    CustomerProfile.objects.filter(user=user).update(phone=OTHER_NUMBER)
    prefs = _prefs(user)
    prefs.sms_marketing = True

    saved = _save_in_admin(prefs, ["sms_marketing"])

    # Saving something else doesn't vouch for the changed number
    assert saved.sms_verified_phone == NUMBER
    assert saved.sms_current_number_is_verified() is False


def test_consent_ip_is_the_visitors_address_not_a_forwarded_header():
    user = _customer()
    _code_on_record(user, NUMBER, code="482913")
    client = APIClient()
    client.force_authenticate(user=user)

    response = client.post(
        reverse("accounts_api:sms_verify"),
        {"code": "482913", "phone_number": NUMBER},
        format="json",
        REMOTE_ADDR="203.0.113.9",
        HTTP_X_FORWARDED_FOR="198.51.100.77",
    )

    assert response.status_code == 200, response.content
    assert _prefs(user).consent_ip == "203.0.113.9"


def test_customers_verified_before_the_upgrade_stay_verified_for_their_profile_number():
    keep_verified_numbers = importlib.import_module(
        "accounts.migrations.0004_sms_verified_number"
    ).keep_verified_numbers
    verified = _customer(phone=NUMBER_WRITTEN_OTHERWISE)
    verified_without_phone = _customer(phone="")
    not_verified = _customer(phone=OTHER_NUMBER)
    CommunicationPreference.objects.filter(user__in=[verified, verified_without_phone]).update(
        sms_verified=True, sms_verified_phone=""
    )

    keep_verified_numbers(apps, None)

    assert _prefs(verified).sms_verified_phone == NUMBER_WRITTEN_OTHERWISE
    assert _prefs(verified).sms_current_number_is_verified() is True
    assert _prefs(verified_without_phone).sms_verified_phone == ""
    assert _prefs(verified_without_phone).sms_current_number_is_verified() is False
    assert _prefs(not_verified).sms_verified_phone == ""


def _customer_export(email, phone, preferences):
    """A customer as another store's full migration exports them."""
    return {
        "items": [
            {"_model": "User", "email": email, "username": email.split("@")[0], "is_active": True},
            {"_model": "CustomerProfile", "_user_email": email, "phone": phone},
            {"_model": "CommunicationPreference", "_user_email": email, **preferences},
        ]
    }


def test_customer_imported_from_a_store_before_the_upgrade_stays_verified(twilio):
    from migration.sync.serializers.customers import CustomersSerializer

    # Stores before 1.9.2 export sms_verified without the number that was verified
    export = _customer_export(
        "imported@example.com",
        NUMBER,
        {"sms_enabled": True, "sms_transactional": True, "sms_verified": True},
    )

    result = CustomersSerializer().import_data(export)

    assert result["failed"] == 0, result
    prefs = CommunicationPreference.objects.get(user__email="imported@example.com")
    assert prefs.sms_verified_phone == NUMBER
    assert prefs.sms_current_number_is_verified() is True
    sent = SMSSendingService().send_sms(
        NUMBER, "Your order has shipped", message_type="order_shipped"
    )
    assert sent["success"] is True, sent


def test_imported_verified_number_is_kept_as_exported():
    from migration.sync.serializers.customers import CustomersSerializer

    # A 1.9.2 store exports the number; a profile number changed since isn't vouched for
    export = _customer_export(
        "moved@example.com",
        OTHER_NUMBER,
        {"sms_verified": True, "sms_verified_phone": NUMBER},
    )

    CustomersSerializer().import_data(export)

    prefs = CommunicationPreference.objects.get(user__email="moved@example.com")
    assert prefs.sms_verified_phone == NUMBER
    assert prefs.sms_current_number_is_verified() is False

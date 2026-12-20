"""A subscriber's own name can't turn a campaign link into the store's redirect elsewhere.

Campaign links are counted: each goes through the store's click address, signed to open
where it points. They used to be counted after each subscriber's merge fields were filled
in, and a link to any site was counted, so a subscriber whose first or last name sat
inside a link (``href="/[[first_name]]"`` with a name of ``/evil.example``) got a link on
the store that redirected to any site: one to pass on as the store's own. Here a campaign
whose links take names is sent, as a broadcast and from a journey, to subscribers with
hostile names, and every counted link in their emails is followed through the store's
click address, as a mail client would: each one leads to the store or to a site the
campaign itself links to.
"""

import re
from html.parser import HTMLParser
from urllib.parse import parse_qs, unquote, urljoin, urlsplit

import pytest
from django.contrib.auth import get_user_model
from django.test import Client

from accounts.models import CommunicationPreference
from email_marketing.models import Campaign, Subscriber
from email_marketing.services.campaigns import send_campaign, send_campaign_to_subscriber
from email_system.models import EmailAccount, EmailOutbox
from tests.factories import EmailAccountFactory
from tests.rbac.owner_mail import STORE_HOST, make_live_store

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integrity,
    pytest.mark.usefixtures("no_background_work", "live_store"),
]

PARTNER_HOST = "partner.example.com"
EVIL = "evil.example"
CAMPAIGN_LINKS = [
    "/[[first_name]]",
    "/sale/[[last_name]]",
    "https://[[last_name]]/",
    "https://[[first_name]]/welcome",
    "https://partner.example.com[[first_name]]/offer",
    "https://partner.example.com[[last_name]]",
    "https://partner.example.com/offer/[[first_name]]",
    "https://shop.test.invalid/[[last_name]]",
    "/{{ first_name }}",
]
# (first name, last name): each makes one of the links above lead to another site
HOSTILE_NAMES = [
    ("/evil.example/steal", EVIL),
    ("\\evil.example", "evil.example:443"),
    ("\t/evil.example", "@evil.example"),
    ("@evil.example", ".evil.example"),
    (".evil.example", "evil.example/"),
    ("%2F%2Fevil.example", "EVIL.EXAMPLE"),
    ("evil.example", "\\@evil.example"),
]


@pytest.fixture
def live_store(monkeypatch, settings, site_settings):
    return make_live_store(monkeypatch, settings, site_settings)


@pytest.fixture
def campaign(live_store):
    account = EmailAccountFactory(default=True, purpose=EmailAccount.PURPOSE_BOTH)
    buttons = "".join(
        f'<mj-button href="{href}">Link {index}</mj-button>'
        for index, href in enumerate(CAMPAIGN_LINKS)
    )
    return Campaign.objects.create(
        site_id=1,
        name="Spring",
        subject="Spring for [[first_name]]",
        message_type="newsletter",
        html_content=(
            "<mjml><mj-body><mj-section><mj-column>"
            "<mj-text>Hello [[first_name]] [[last_name]]</mj-text>"
            f"{buttons}</mj-column></mj-section></mj-body></mjml>"
        ),
        from_account=account,
        status=Campaign.STATUS_DRAFT,
    )


def _anonymous_reader(index, first_name, last_name):
    return Subscriber.objects.create(
        site_id=1,
        email=f"reader{index}@customer.test.invalid",
        first_name=first_name,
        last_name=last_name,
        status=Subscriber.STATUS_ACTIVE,
        marketing_opt_in=True,
        marketing_verified=True,
    )


def _registered_reader(index, first_name, last_name):
    """A customer with an account, whose own names fill the merge fields."""
    user = get_user_model().objects.create_user(
        f"customer{index}",
        f"customer{index}@customer.test.invalid",
        "not-a-real-password",
        first_name=first_name,
        last_name=last_name,
    )
    prefs, _ = CommunicationPreference.get_or_create_for_user(user)
    prefs.email_marketing = True
    prefs.email_verified = True
    prefs.save()
    return Subscriber.objects.create(
        site_id=1, email=user.email, user=user, status=Subscriber.STATUS_ACTIVE
    )


class _Links(HTMLParser):
    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.hrefs = []
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        if tag == "a" and dict(attrs).get("href"):
            self.hrefs.append(dict(attrs)["href"])


def _follow_counted_links(outbox):
    """Follow each counted link of an email through the store; return where each leads."""
    client = Client()
    landings = []
    for href in _Links(outbox.html_body).hrefs:
        if "/track/click/" not in href:
            continue
        parts = urlsplit(href)
        response = client.get(f"{parts.path}?{parts.query}")
        assert response.status_code == 302, (href, response.status_code)
        landings.append((parse_qs(parts.query)["url"][0], response["Location"]))
    return landings


def _landing_host(location):
    """The site a browser opens for a redirect's Location, as it reads one.

    A browser drops tabs and line breaks before reading an address. A host that still
    holds one (sent percent-encoded) is no host at all: the link leads nowhere.
    """
    url = re.sub(r"[\t\n\r]", "", urljoin(f"https://{STORE_HOST}/", location))
    return unquote(urlsplit(url).hostname or "").strip("\t\n\r")


def assert_counted_links_stay_on_known_sites(outbox):
    landings = _follow_counted_links(outbox)

    hosts = {_landing_host(landing) for _url, landing in landings}
    assert hosts <= {STORE_HOST, PARTNER_HOST}, landings
    # The campaign's own links are still counted
    assert PARTNER_HOST in hosts and STORE_HOST in hosts, landings


@pytest.mark.parametrize(("first_name", "last_name"), HOSTILE_NAMES)
def test_a_broadcast_never_signs_a_redirect_a_subscribers_name_points_elsewhere(
    campaign, first_name, last_name
):
    readers = [
        _anonymous_reader(0, first_name, last_name),
        _registered_reader(1, first_name, last_name),
    ]

    result = send_campaign(campaign, recipients=readers)

    assert result["queued"] == len(readers), result
    outboxes = EmailOutbox.objects.filter(to_email__in=[r.email for r in readers])
    assert outboxes.count() == len(readers)
    for outbox in outboxes:
        assert outbox.status == "queued"
        assert_counted_links_stay_on_known_sites(outbox)


@pytest.mark.parametrize(("first_name", "last_name"), HOSTILE_NAMES)
def test_a_journey_email_never_signs_a_redirect_a_subscribers_name_points_elsewhere(
    campaign, first_name, last_name
):
    reader = _registered_reader(0, first_name, last_name)

    result = send_campaign_to_subscriber(campaign, reader)

    assert result["queued"], result
    assert_counted_links_stay_on_known_sites(EmailOutbox.objects.get(pk=result["outbox_id"]))


def test_a_subscribers_ordinary_name_in_a_link_to_the_campaigns_site_is_still_counted(
    campaign,
):
    reader = _anonymous_reader(0, "Ann", "Lee")

    result = send_campaign_to_subscriber(campaign, reader)

    landings = dict(_follow_counted_links(EmailOutbox.objects.get(pk=result["outbox_id"])))
    assert landings.get("https://partner.example.com/offer/Ann") == (
        "https://partner.example.com/offer/Ann"
    )
    assert any(url.startswith("/sale/Lee") for url in landings), landings


def test_the_click_address_never_opens_another_site_for_a_link_it_did_not_sign(campaign):
    reader = _anonymous_reader(0, "Ann", "Lee")
    outbox = EmailOutbox.objects.get(pk=send_campaign_to_subscriber(campaign, reader)["outbox_id"])
    counted = next(
        href
        for href in _Links(outbox.html_body).hrefs
        if "/track/click/" in href and "partner.example.com" in href
    )
    parts = urlsplit(counted)
    query = parse_qs(parts.query)

    response = Client().get(parts.path, {"url": f"https://{EVIL}/offer/", "s": query["s"][0]})

    assert response.status_code == 404

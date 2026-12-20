"""Where an affiliate tracking link may send a shopper.

A link's /affiliate/t/<code>/ address is the store's own, so it must only lead
to the store's pages, or to partner sites its program lists: otherwise any
approved affiliate could use the store's address to send shoppers anywhere.
Destinations are checked when a link is created or changed through the API or
in the admin, and again when a shopper follows the link.

The store answers on store.test (ALLOWED_HOSTS), www.store.test (the site
domain) and shop.store.test (the configured domain). ALLOWED_HOSTS also lists
loopback names, IP addresses and wildcards, none of which count as the store's.
"""

from decimal import Decimal

import pytest
from django.contrib.sites.models import SITE_CACHE, Site
from django.core.exceptions import ValidationError
from django.test import Client
from django.urls import NoReverseMatch, reverse

from affiliate.models import Click, Link
from affiliate.services.destinations import is_allowed_destination
from tests.affiliate.support import api_client, browser, form_data, make_program

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("no_background_work")]

STORE_HOSTS = ["store.test", "localhost", "127.0.0.1", "[::1]", "*", ".wild.test", "testserver"]


@pytest.fixture(autouse=True)
def store_hosts(settings, monkeypatch):
    settings.ALLOWED_HOSTS = STORE_HOSTS
    Site.objects.update_or_create(pk=1, defaults={"domain": "www.store.test", "name": "Store"})
    SITE_CACHE.clear()
    monkeypatch.setattr(
        "domain_ssl.services.domain_service.get_current_domain", lambda: "shop.store.test"
    )
    yield
    SITE_CACHE.clear()


def _links_url(link=None):
    if link is None:
        return reverse("affiliate_api:link-list")
    return reverse("affiliate_api:link-detail", args=[link.pk])


def _create(user, program, destination):
    data = {"program": program.pk, "destination_url": destination}
    return api_client(user).post(_links_url(), data, format="json")


def _follow(link):
    return Client(HTTP_HOST="store.test").get(reverse("affiliate:track", args=[link.link_code]))


STORE_PAGES = [
    "https://store.test/products/blue-shirt/",
    "http://store.test/",
    "https://store.test:443/sale/",
    "https://www.store.test/sale/?utm_source=partner",
    "https://shop.store.test/new/",
]

ELSEWHERE = [
    pytest.param("https://evil.test/", id="another-site"),
    pytest.param("https://store.test.evil.test/", id="store-name-as-subdomain"),
    pytest.param("https://evilstore.test/", id="store-name-as-suffix"),
    pytest.param("https://a.wild.test/", id="wildcard-allowed-host"),
    pytest.param("https://anything.test/", id="star-allowed-host"),
    pytest.param("https://store.test@evil.test/", id="userinfo-hiding-the-host"),
    pytest.param("https://shopper:secret@store.test/", id="userinfo-on-the-store"),
    pytest.param("https://evil.test\\@store.test/", id="backslash-trick"),
    pytest.param("//evil.test/", id="scheme-relative"),
    pytest.param("ftp://store.test/file", id="not-http"),
    pytest.param("https://store.test:8443/", id="other-port"),
    pytest.param("http://store.test:443/", id="https-port-over-http"),
    pytest.param("http://localhost/", id="loopback-name"),
    pytest.param("http://127.0.0.1/", id="loopback-ip"),
    pytest.param("http://[::1]/", id="loopback-ipv6"),
    pytest.param("http://10.0.0.5/", id="private-ip"),
    pytest.param("javascript:alert(document.cookie)", id="script"),
    pytest.param("JavaScript://store.test/%0Aalert(1)", id="script-disguised"),
    pytest.param("data:text/html,<script>alert(1)</script>", id="data"),
]


# ---------------------------------------------------------------------------
# The rules
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("destination", STORE_PAGES)
def test_a_link_may_lead_to_the_stores_own_pages(program, destination):
    assert is_allowed_destination(destination, program) is True


@pytest.mark.parametrize("destination", ELSEWHERE)
def test_a_link_may_not_lead_anywhere_else(program, destination):
    assert is_allowed_destination(destination, program) is False


def test_a_link_may_use_the_port_the_stores_domain_names(program, monkeypatch):
    monkeypatch.setattr(
        "domain_ssl.services.domain_service.get_current_domain", lambda: "shop.store.test:8000"
    )

    assert is_allowed_destination("http://shop.store.test:8000/a", program) is True
    assert is_allowed_destination("http://shop.store.test:9000/a", program) is False


@pytest.mark.parametrize(
    ("site_domain", "configured", "destination"),
    [
        ("localhost:8000", "", "http://localhost:8000/products/"),
        ("www.store.test", "127.0.0.1:8000", "http://127.0.0.1:8000/products/"),
        ("10.0.0.5", "", "http://10.0.0.5/"),
    ],
)
def test_a_store_set_up_on_a_loopback_or_ip_address_never_makes_it_a_link_destination(
    program, monkeypatch, site_domain, configured, destination
):
    Site.objects.filter(pk=1).update(domain=site_domain)
    SITE_CACHE.clear()
    monkeypatch.setattr("domain_ssl.services.domain_service.get_current_domain", lambda: configured)

    assert is_allowed_destination(destination, program) is False
    # The store's real name still works
    assert is_allowed_destination("https://store.test/products/", program) is True


def test_a_program_can_let_links_lead_to_partner_sites(program):
    program.allowed_destination_hosts = "partner.test\nOther-Partner.test"
    program.full_clean()
    program.save()

    assert is_allowed_destination("https://partner.test/p", program) is True
    assert is_allowed_destination("http://other-partner.test/", program) is True
    # Only the hosts listed, on the usual ports
    assert is_allowed_destination("https://shop.partner.test/", program) is False
    assert is_allowed_destination("https://partner.test:8443/", program) is False
    assert is_allowed_destination("https://partner.test@evil.test/", program) is False
    # Another program's partners are not this one's
    other = make_program(program.merchant, name="Other")
    assert is_allowed_destination("https://partner.test/p", other) is False


@pytest.mark.parametrize(
    "hosts",
    ["*.partner.test", "https://partner.test/", "partner.test/path", "partner.test:8443"],
)
def test_partner_sites_are_listed_as_host_names_only(program, hosts):
    program.allowed_destination_hosts = hosts

    with pytest.raises(ValidationError) as refused:
        program.full_clean()

    assert "allowed_destination_hosts" in refused.value.message_dict


def test_partner_sites_can_be_listed_one_per_line_or_separated_by_commas(program):
    program.allowed_destination_hosts = "partner.test, Other.Test\n\nthird.test"

    program.full_clean()


@pytest.mark.parametrize("host", ["127.0.0.1", "localhost", "10.0.0.5"])
def test_a_program_cannot_send_links_to_a_loopback_name_or_ip_address(program, host):
    program.allowed_destination_hosts = host
    try:
        program.full_clean()
    except ValidationError:
        return  # refused where the merchant enters it

    assert is_allowed_destination(f"http://{host}/", program) is False


# ---------------------------------------------------------------------------
# Through the API
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("destination", STORE_PAGES[:2])
def test_an_affiliate_can_create_a_link_to_the_store(affiliate, program, destination):
    response = _create(affiliate.user, program, destination)

    assert response.status_code == 201, response.content
    assert Link.objects.get().destination_url == destination


@pytest.mark.parametrize("destination", ELSEWHERE)
def test_an_affiliate_cannot_create_a_link_to_anywhere_else(affiliate, program, destination):
    response = _create(affiliate.user, program, destination)

    assert response.status_code == 400
    assert "destination_url" in response.json()
    assert not Link.objects.exists()


def test_an_affiliate_can_create_a_link_to_a_partner_site_the_program_lists(affiliate, program):
    program.allowed_destination_hosts = "partner.test"
    program.save()

    response = _create(affiliate.user, program, "https://partner.test/landing")

    assert response.status_code == 201, response.content


def test_changing_a_links_destination_is_checked_too(affiliate, program, marketing_manager):
    link = Link.objects.create(
        affiliate=affiliate, program=program, destination_url="https://store.test/a"
    )

    whole = {"affiliate": affiliate.pk, "program": program.pk, "label": "x"}

    for user in (affiliate.user, marketing_manager):
        client = api_client(user)
        patched = client.patch(
            _links_url(link), {"destination_url": "https://evil.test/"}, format="json"
        )
        put = client.put(
            _links_url(link), {**whole, "destination_url": "https://evil.test/"}, format="json"
        )
        assert [patched.status_code, put.status_code] == [400, 400]
        assert "destination_url" in patched.json() and "destination_url" in put.json()

    link.refresh_from_db()
    assert link.destination_url == "https://store.test/a"

    client = api_client(affiliate.user)
    moved = client.patch(
        _links_url(link), {"destination_url": "https://store.test/b"}, format="json"
    )
    replaced = client.put(
        _links_url(link), {**whole, "destination_url": "https://store.test/c"}, format="json"
    )
    assert [moved.status_code, replaced.status_code] == [200, 200]
    link.refresh_from_db()
    assert link.destination_url == "https://store.test/c"


def test_an_older_link_to_another_site_can_still_be_relabelled(affiliate, program):
    older = Link.objects.create(
        affiliate=affiliate, program=program, destination_url="https://evil.test/"
    )

    response = api_client(affiliate.user).patch(
        _links_url(older), {"label": "Spring"}, format="json"
    )

    assert response.status_code == 200
    older.refresh_from_db()
    assert older.label == "Spring"


# ---------------------------------------------------------------------------
# Following a link
# ---------------------------------------------------------------------------


def test_following_a_link_leads_to_its_destination_on_the_store(affiliate, program):
    link = Link.objects.create(
        affiliate=affiliate, program=program, destination_url="https://store.test/sale/"
    )

    response = _follow(link)

    assert response.status_code == 302
    assert response["Location"] == "https://store.test/sale/"
    assert f"aff_{program.pk}" in response.cookies
    assert Click.objects.filter(link=link).count() == 1


@pytest.mark.parametrize(
    "destination", ["https://evil.test/", "javascript:alert(1)", "http://127.0.0.1:8080/admin"]
)
def test_following_an_older_link_to_another_site_leads_to_the_store_home(
    affiliate, program, destination
):
    link = Link.objects.create(affiliate=affiliate, program=program, destination_url=destination)

    response = _follow(link)

    assert response.status_code == 302
    assert response["Location"] == "/"
    # The click still counts for the affiliate
    assert f"aff_{program.pk}" in response.cookies


def test_following_a_link_to_a_partner_site_the_program_stopped_listing_leads_home(
    affiliate, program
):
    program.allowed_destination_hosts = "partner.test"
    program.save()
    link = Link.objects.create(
        affiliate=affiliate, program=program, destination_url="https://partner.test/p"
    )
    assert _follow(link)["Location"] == "https://partner.test/p"

    program.allowed_destination_hosts = ""
    program.save()

    assert _follow(link)["Location"] == "/"


# ---------------------------------------------------------------------------
# In the admin
# ---------------------------------------------------------------------------


def test_the_link_admin_refuses_a_destination_on_another_site(owner, affiliate, program):
    client = browser(owner)
    add_url = reverse("admin:affiliate_link_add")
    data = {
        "affiliate": affiliate.pk,
        "program": program.pk,
        "destination_url": "https://evil.test/",
        "label": "",
        "is_active": "on",
    }

    refused = client.post(add_url, data)

    assert refused.status_code == 200
    assert "destination_url" in refused.context["adminform"].form.errors
    assert not Link.objects.exists()

    accepted = client.post(add_url, {**data, "destination_url": "https://store.test/p"})
    assert accepted.status_code == 302
    assert Link.objects.get().destination_url == "https://store.test/p"


def test_the_link_admin_checks_a_changed_destination_or_program(owner, affiliate, program):
    program.allowed_destination_hosts = "partner.test"
    program.save()
    other_program = make_program(owner, name="No partners", commission_value=Decimal("1"))
    link = Link.objects.create(
        affiliate=affiliate, program=program, destination_url="https://partner.test/p"
    )
    client = browser(owner)
    url = reverse("admin:affiliate_link_change", args=[link.pk])
    data = form_data(client.get(url))

    to_elsewhere = client.post(url, {**data, "destination_url": "https://evil.test/"})
    to_a_program_without_the_partner = client.post(url, {**data, "program": other_program.pk})
    relabelled = client.post(url, {**data, "label": "Spring"})

    assert [
        to_elsewhere.status_code,
        to_a_program_without_the_partner.status_code,
        relabelled.status_code,
    ] == [200, 200, 302]
    link.refresh_from_db()
    assert (link.destination_url, link.program, link.label) == (
        "https://partner.test/p",
        program,
        "Spring",
    )


def test_an_older_link_to_another_site_can_still_be_edited_in_the_admin(owner, affiliate, program):
    older = Link.objects.create(
        affiliate=affiliate, program=program, destination_url="https://evil.test/"
    )
    client = browser(owner)
    url = reverse("admin:affiliate_link_change", args=[older.pk])
    data = form_data(client.get(url))

    relabelled = client.post(url, {**data, "label": "Old one"})
    still_elsewhere = client.post(url, {**data, "destination_url": "https://evil2.test/"})

    assert [relabelled.status_code, still_elsewhere.status_code] == [302, 200]
    older.refresh_from_db()
    assert (older.label, older.destination_url) == ("Old one", "https://evil.test/")


def test_links_edited_on_the_affiliates_admin_page_are_checked(owner, affiliate, program):
    link = Link.objects.create(
        affiliate=affiliate, program=program, destination_url="https://store.test/a"
    )
    client = browser(owner)
    url = reverse("admin:affiliate_affiliate_change", args=[affiliate.pk])
    data = form_data(client.get(url))
    field = next(
        key
        for key, value in data.items()
        if key.endswith("-destination_url") and value == "https://store.test/a"
    )

    refused = client.post(url, {**data, field: "https://evil.test/"})
    accepted = client.post(url, {**data, field: "https://store.test/b"})

    assert [refused.status_code, accepted.status_code] == [200, 302]
    link.refresh_from_db()
    assert link.destination_url == "https://store.test/b"


# ---------------------------------------------------------------------------
# The conversion postback
# ---------------------------------------------------------------------------


def test_there_is_no_anonymous_conversion_postback(affiliate, program):
    with pytest.raises(NoReverseMatch):
        reverse("affiliate:postback")

    client = Client(HTTP_HOST="store.test")
    posted = client.post("/en/affiliate/t/postback/", {"order_id": "1", "order_total": "100"})
    fetched = client.get("/en/affiliate/t/postback/")

    assert posted.status_code in (404, 405)
    assert fetched.status_code == 404
    assert not Click.objects.exists()

"""Announcements show only the editor's formatting, and only web, mail, phone or store links.

The title and body come from a small editor (bold, italic, colour) and used to be
printed with |safe in the storefront header and returned as they were by the
public API, so a member of staff could put script into every storefront page.
The custom link was not checked either (``javascript:...``).
"""

import pytest
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.template.loader import render_to_string
from django.test import RequestFactory
from rest_framework.test import APIClient

from announcements.models import Announcement
from announcements.templatetags.announcements_tags import get_active_announcements

PAYLOAD = '<b>Sale</b><img src=x onerror="alert(1)"><script>alert(2)</script>'
CACHE_KEYS = ("active_announcements", "active_announcements_en")


@pytest.fixture(autouse=True)
def _fresh_announcement_cache():
    for key in CACHE_KEYS:
        cache.delete(key)
    yield
    for key in CACHE_KEYS:
        cache.delete(key)


def _stored_as_is(**fields):
    """An announcement whose fields bypass save(), as content saved before this fix."""
    ann = Announcement.objects.create(title="placeholder", is_enabled=True)
    Announcement.objects.filter(pk=ann.pk).update(**fields)
    ann.refresh_from_db()
    return ann


def _assert_inert(html):
    lowered = html.lower()
    assert "<script" not in lowered and "onerror" not in lowered and "javascript:" not in lowered


@pytest.mark.django_db
def test_announcement_text_is_cleaned_when_saved():
    ann = Announcement.objects.create(
        title=PAYLOAD,
        body='<p><i>Details</i><iframe src="https://attacker.example"></iframe></p>',
        translations={"es": {"title": "<script>x()</script><b>Oferta</b>", "link_text": "Ver"}},
    )

    ann.refresh_from_db()
    assert ann.title == "<b>Sale</b>"
    assert ann.body == "<p><i>Details</i></p>"
    assert ann.translations["es"] == {"title": "<b>Oferta</b>", "link_text": "Ver"}


@pytest.mark.django_db
@pytest.mark.parametrize("url", ["javascript:alert(1)", "data:text/html,x", " JaVaScRiPt:x"])
def test_a_custom_link_that_is_not_a_web_link_is_refused(url):
    ann = Announcement(title="Sale", link_type="custom_url", custom_url=url)

    with pytest.raises(ValidationError) as error:
        ann.full_clean()

    assert "custom_url" in error.value.message_dict


@pytest.mark.django_db
@pytest.mark.parametrize("url", ["https://example.com/sale", "/sale/", "mailto:a@example.com"])
def test_web_mail_and_store_links_are_accepted(url):
    Announcement(title="Sale", link_type="custom_url", custom_url=url).full_clean()


@pytest.mark.django_db
def test_a_stored_javascript_link_is_never_resolved():
    ann = _stored_as_is(link_type="custom_url", custom_url="javascript:alert(1)")

    assert ann.get_resolved_url() is None


@pytest.mark.django_db
def test_a_link_cached_before_the_fix_is_dropped_on_render():
    ann = _stored_as_is(title="Sale")
    ann.resolved_url = "javascript:alert(1)"
    cache.set("active_announcements_en", [ann], 300)
    request = RequestFactory().get("/")
    request.LANGUAGE_CODE = "en"

    (rendered,) = get_active_announcements({"request": request})

    assert rendered.resolved_url is None


@pytest.mark.django_db
def test_the_storefront_header_shows_stored_announcement_markup_inert():
    from design.header_footer_models import HeaderTemplate

    _stored_as_is(title=PAYLOAD, link_type="custom_url", custom_url="javascript:alert(3)")
    header = HeaderTemplate.objects.create(
        name="Header", slug="announcement-header", enable_notification_zone=True
    )
    request = RequestFactory().get("/")
    request.LANGUAGE_CODE = "en"

    html = render_to_string(
        "design/components/header.html", {"header": header, "zones": {}, "request": request}
    )

    assert "<b>Sale</b>" in html
    _assert_inert(html)


@pytest.mark.django_db
def test_the_announcements_api_returns_cleaned_html():
    ann = _stored_as_is(
        title=PAYLOAD,
        body='<p>Body<a href="javascript:alert(1)">x</a></p>',
        link_type="custom_url",
        custom_url="javascript:alert(4)",
    )
    client = APIClient()

    listing = client.get("/api/announcements/active/").json()["announcements"]
    detail = client.get(f"/api/announcements/{ann.pk}/detail/").json()

    item = next(a for a in listing if a["id"] == ann.pk)
    assert item["title"] == "<b>Sale</b>"
    assert item["link_url"] is None
    assert detail["title"] == "<b>Sale</b>"
    assert detail["body"] == "<p>Bodyx</p>"
    assert detail["link_url"] is None

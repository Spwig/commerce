"""The page builder's write endpoints need the CSRF token and a JSON body.

The endpoints used to be CSRF-exempt, accept the merchant's session and read any
body as JSON. The session cookie is SameSite=Lax, so a page elsewhere on the same
site could send a ``text/plain`` POST with no token while the merchant was signed
in and change the elements, ordering and settings of a published page.

Every request here comes from a browser that is signed in as the merchant and has
the builder open, so the CSRF cookie is present. Only the token and the body vary.
"""

import base64
import json
from collections.abc import Callable
from dataclasses import dataclass
from io import BytesIO
from urllib.parse import urlencode

import pytest
from django.test import Client
from django.test.client import BOUNDARY, MULTIPART_CONTENT, encode_multipart
from django.urls import URLPattern, URLResolver, reverse
from PIL import Image

from page_builder.models import Element, Page, PagePublishHistory, PageVersion
from tests.factories import ProductFactory
from visibility.models import RuleGroup, RuleGroupMember, VisibilityRule

MODEL_BACKEND = "django.contrib.auth.backends.ModelBackend"

pytestmark = pytest.mark.django_db


# ---------------------------------------------------------------------------
# What the merchant has: a published page with two elements, a working draft,
# and a rule group with one rule.
# ---------------------------------------------------------------------------


@dataclass
class Store:
    page: Page
    first: Element
    second: Element
    published_version: PageVersion
    group: RuleGroup
    rule: VisibilityRule


@pytest.fixture
def store(merchant, media_in_tmp):
    page = Page.objects.create(title="Spring sale", slug="spring-sale", status="draft")
    first = Element.objects.create(page=page, element_type="text", name="Intro", order=0)
    second = Element.objects.create(page=page, element_type="heading", name="Offer", order=1)
    published_version = page.publish_current_draft(user=merchant, notes="Launch")
    page.create_draft_version(user=merchant, description="Working copy")

    group = RuleGroup.objects.create(name="Shoppers in NZ", logic_operator="AND")
    rule = VisibilityRule.objects.create(
        name="In NZ", rule_type="geo_country", operator="equals", value={"value": "NZ"}
    )
    RuleGroupMember.objects.create(rule_group=group, rule=rule, order=0)
    return Store(page, first, second, published_version, group, rule)


def _png_data_url():
    buffer = BytesIO()
    Image.new("RGB", (8, 6), (200, 30, 30)).save(buffer, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()


def _name(model, pk):
    return model.objects.filter(pk=pk).values_list("name", flat=True).first()


# ---------------------------------------------------------------------------
# Every write the builder makes. ``payload`` is the JSON body the builder sends
# (None: the request has no body), ``took_effect`` says whether it was applied.
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Write:
    label: str
    method: str
    route: str
    args: Callable[[Store], list]
    payload: Callable[[Store], dict] | None
    took_effect: Callable[[Store], bool]

    def url(self, store):
        return reverse(f"page_builder_api:{self.route}", args=self.args(store))


WRITES = [
    Write(
        "create element",
        "POST",
        "elements",
        lambda s: [],
        lambda s: {"page_id": s.page.pk, "element_type": "text", "name": "Injected"},
        lambda s: Element.objects.filter(name="Injected").exists(),
    ),
    Write(
        "update element (PATCH)",
        "PATCH",
        "element_detail",
        lambda s: [s.first.pk],
        lambda s: {"name": "Renamed by PATCH"},
        lambda s: _name(Element, s.first.pk) == "Renamed by PATCH",
    ),
    Write(
        "update element (PUT)",
        "PUT",
        "element_detail",
        lambda s: [s.first.pk],
        lambda s: {"name": "Renamed by PUT"},
        lambda s: _name(Element, s.first.pk) == "Renamed by PUT",
    ),
    Write(
        "delete element",
        "DELETE",
        "element_detail",
        lambda s: [s.second.pk],
        None,
        lambda s: not Element.objects.filter(pk=s.second.pk).exists(),
    ),
    Write(
        "reorder elements",
        "POST",
        "reorder_elements",
        lambda s: [],
        lambda s: {"element_orders": [{"id": s.first.pk, "order": 7}]},
        lambda s: Element.objects.get(pk=s.first.pk).order == 7,
    ),
    Write(
        "page settings (PATCH)",
        "PATCH",
        "update_page_settings",
        lambda s: [s.page.pk],
        lambda s: {"meta_title": "Retitled by PATCH"},
        lambda s: Page.objects.get(pk=s.page.pk).meta_title == "Retitled by PATCH",
    ),
    Write(
        "page settings (PUT)",
        "PUT",
        "update_page_settings",
        lambda s: [s.page.pk],
        lambda s: {"meta_title": "Retitled by PUT"},
        lambda s: Page.objects.get(pk=s.page.pk).meta_title == "Retitled by PUT",
    ),
    Write(
        "create rule group",
        "POST",
        "rule_groups",
        lambda s: [],
        lambda s: {"name": "Injected group"},
        lambda s: RuleGroup.objects.filter(name="Injected group").exists(),
    ),
    Write(
        "update rule group (PATCH)",
        "PATCH",
        "rule_group_detail",
        lambda s: [s.group.pk],
        lambda s: {"name": "Group renamed by PATCH"},
        lambda s: _name(RuleGroup, s.group.pk) == "Group renamed by PATCH",
    ),
    Write(
        "update rule group (PUT)",
        "PUT",
        "rule_group_detail",
        lambda s: [s.group.pk],
        lambda s: {"name": "Group renamed by PUT"},
        lambda s: _name(RuleGroup, s.group.pk) == "Group renamed by PUT",
    ),
    Write(
        "delete rule group",
        "DELETE",
        "rule_group_detail",
        lambda s: [s.group.pk],
        None,
        lambda s: not RuleGroup.objects.filter(pk=s.group.pk).exists(),
    ),
    Write(
        "rule group structure (PUT)",
        "PUT",
        "rule_group_structure",
        lambda s: [s.group.pk],
        lambda s: {"name": "Restructured by PUT", "rules": []},
        lambda s: _name(RuleGroup, s.group.pk) == "Restructured by PUT",
    ),
    Write(
        "rule group structure (POST)",
        "POST",
        "rule_group_structure",
        lambda s: [s.group.pk],
        lambda s: {"name": "Restructured by POST", "rules": []},
        lambda s: _name(RuleGroup, s.group.pk) == "Restructured by POST",
    ),
    Write(
        "create visibility rule",
        "POST",
        "rules",
        lambda s: [],
        lambda s: {
            "name": "Injected rule",
            "rule_type": "geo_country",
            "operator": "equals",
            "value": {"value": "AU"},
        },
        lambda s: VisibilityRule.objects.filter(name="Injected rule").exists(),
    ),
    Write(
        "update visibility rule (PATCH)",
        "PATCH",
        "rule_detail",
        lambda s: [s.rule.pk],
        lambda s: {"name": "Rule renamed by PATCH"},
        lambda s: _name(VisibilityRule, s.rule.pk) == "Rule renamed by PATCH",
    ),
    Write(
        "update visibility rule (PUT)",
        "PUT",
        "rule_detail",
        lambda s: [s.rule.pk],
        lambda s: {"name": "Rule renamed by PUT"},
        lambda s: _name(VisibilityRule, s.rule.pk) == "Rule renamed by PUT",
    ),
    Write(
        "delete visibility rule",
        "DELETE",
        "rule_detail",
        lambda s: [s.rule.pk],
        None,
        lambda s: not VisibilityRule.objects.filter(pk=s.rule.pk).exists(),
    ),
    Write(
        "capture thumbnail",
        "POST",
        "capture_thumbnail",
        lambda s: [s.page.pk],
        lambda s: {"image_data": _png_data_url()},
        lambda s: bool(Page.objects.get(pk=s.page.pk).preview_thumbnail),
    ),
    Write(
        "save draft",
        "POST",
        "save_draft",
        lambda s: [s.page.pk],
        lambda s: {"description": "Saved from the test"},
        lambda s: s.page.versions.filter(change_description="Saved from the test").exists(),
    ),
    Write(
        "publish",
        "POST",
        "publish",
        lambda s: [s.page.pk],
        lambda s: {"notes": "Published from the test"},
        lambda s: s.page.publish_history.filter(publish_notes="Published from the test").exists(),
    ),
    Write(
        "revert",
        "POST",
        "revert",
        lambda s: [s.page.pk, s.published_version.pk],
        lambda s: {},
        lambda s: s.page.versions.filter(change_description__startswith="Reverted to").exists(),
    ),
]

WRITES_WITH_A_BODY = [write for write in WRITES if write.payload is not None]

# A browser sends these three without asking the server first, from any page.
NOT_JSON = ["text/plain", "form", "multipart"]


def _flat(payload):
    return {
        key: value if isinstance(value, str) else json.dumps(value)
        for key, value in payload.items()
    }


def _encode(payload, encoding):
    """The body and Content-Type a browser would send for ``payload``."""
    if encoding == "json":
        return json.dumps(payload), "application/json"
    if encoding == "text/plain":
        return json.dumps(payload), "text/plain"
    if encoding == "form":
        return urlencode(_flat(payload)), "application/x-www-form-urlencoded"
    if encoding == "multipart":
        return encode_multipart(BOUNDARY, _flat(payload)), MULTIPART_CONTENT
    raise ValueError(encoding)


def send(client, method, url, *, payload=None, encoding="json", token=None):
    """Send a builder request; ``token`` goes in the X-CSRFToken header like fetch() sends it."""
    headers = {"X-CSRFToken": token} if token else {}
    if payload is None:
        return client.generic(method, url, headers=headers)
    body, content_type = _encode(payload, encoding)
    # The test client leaves out Content-Type when the body is empty (an empty
    # form, say); a browser still sends it, so set it here as well.
    return client.generic(
        method, url, body, content_type=content_type, headers=headers, CONTENT_TYPE=content_type
    )


def _send_write(client, write, store, *, encoding="json", token=None):
    payload = write.payload(store) if write.payload else None
    return send(
        client, write.method, write.url(store), payload=payload, encoding=encoding, token=token
    )


# ---------------------------------------------------------------------------
# The token, the body type, and a request that has both
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("write", WRITES, ids=lambda w: w.label)
def test_a_builder_write_without_the_csrf_token_is_refused(
    merchant_browser, builder_csrf_token, store, write
):
    response = _send_write(merchant_browser, write, store)

    assert response.status_code == 403
    assert b"CSRF" in response.content
    assert not write.took_effect(store)


def _not_json_cases():
    for write in WRITES_WITH_A_BODY:
        for encoding in NOT_JSON:
            yield pytest.param(write, encoding, id=f"{write.label}-{encoding}")


@pytest.mark.parametrize("write, encoding", list(_not_json_cases()))
def test_a_builder_write_with_the_token_but_a_body_not_sent_as_json_gets_415(
    merchant_browser, builder_csrf_token, store, write, encoding
):
    response = _send_write(
        merchant_browser, write, store, encoding=encoding, token=builder_csrf_token
    )

    assert response.status_code == 415
    assert not write.took_effect(store)


@pytest.mark.parametrize("write", WRITES, ids=lambda w: w.label)
def test_a_builder_write_with_the_token_and_a_json_body_is_applied(
    merchant_browser, builder_csrf_token, store, write
):
    response = _send_write(merchant_browser, write, store, token=builder_csrf_token)

    assert response.status_code == 200, response.content
    assert write.took_effect(store)


# ---------------------------------------------------------------------------
# Writes sent with no body, and DELETE
# ---------------------------------------------------------------------------


BODYLESS_WRITES = [write for write in WRITES if write.route in ("save_draft", "publish", "revert")]


@pytest.mark.parametrize("write", BODYLESS_WRITES, ids=lambda w: w.label)
@pytest.mark.parametrize("content_type", [None, "application/json"], ids=["no-type", "json-type"])
def test_save_draft_publish_and_revert_accept_an_empty_body(
    merchant_browser, builder_csrf_token, store, write, content_type
):
    """Save-draft and publish may be sent with no body; the builder's revert
    sends Content-Type: application/json with no body."""
    versions = store.page.versions.count()
    publishes = store.page.publish_history.count()
    headers = {"X-CSRFToken": builder_csrf_token}
    if content_type:
        # The test client drops Content-Type when there is no body; fetch() keeps it.
        headers["Content-Type"] = content_type

    response = merchant_browser.generic("POST", write.url(store), headers=headers)

    assert response.wsgi_request.content_type == (content_type or "")
    assert response.wsgi_request.META.get("CONTENT_LENGTH") in (None, "", "0")
    assert response.status_code == 200, response.content
    assert response.json()["success"] is True
    if write.route == "publish":
        assert store.page.publish_history.count() == publishes + 1
    else:
        assert store.page.versions.count() == versions + 1


def test_a_delete_with_the_token_removes_the_element(merchant_browser, builder_csrf_token, store):
    url = reverse("page_builder_api:element_detail", args=[store.second.pk])

    response = send(merchant_browser, "DELETE", url, token=builder_csrf_token)

    assert response.status_code == 200
    assert response.json() == {"success": True}
    assert list(store.page.elements.order_by("pk").values_list("pk", flat=True)) == [store.first.pk]


# ---------------------------------------------------------------------------
# Reading still works without a token
# ---------------------------------------------------------------------------


def test_the_link_and_product_pickers_answer_a_get_without_a_token(merchant_browser):
    product = ProductFactory(name="Picker teapot", status="published")

    links = merchant_browser.get(
        reverse("page_builder_api:link_sources"), {"type": "product", "search": "Picker teapot"}
    )
    found = merchant_browser.get(
        reverse("page_builder_api:product_search"), {"search": "Picker teapot"}
    )

    assert links.status_code == 200
    assert [item["id"] for item in links.json()["products"]] == [product.pk]
    assert found.status_code == 200
    assert [item["id"] for item in found.json()["products"]] == [product.pk]


# ---------------------------------------------------------------------------
# The pages that make these requests hand out a token the endpoints accept
# ---------------------------------------------------------------------------


def test_the_rule_builder_popup_gives_its_script_a_token_that_saves(merchant, csrf_token_from):
    browser = Client(enforce_csrf_checks=True)
    browser.force_login(merchant, backend=MODEL_BACKEND)
    popup = browser.get(reverse("page_builder_admin:rule_builder_popup"))
    assert popup.status_code == 200

    response = send(
        browser,
        "POST",
        reverse("page_builder_api:rule_groups"),
        payload={"name": "Made in the popup", "logic_operator": "AND"},
        token=csrf_token_from(popup),
    )

    assert response.status_code == 200, response.content
    assert RuleGroup.objects.filter(name="Made in the popup").exists()


def test_no_page_builder_api_view_is_exempt_from_the_csrf_check():
    """The middleware skips its check for a view marked csrf_exempt; none may be.

    The one exception is the storefront's read-only personalize endpoint, which
    is served from cached pages that cannot carry a per-session token.
    """
    from page_builder import api_urls

    def walk(patterns):
        for pattern in patterns:
            if isinstance(pattern, URLResolver):
                yield from walk(pattern.url_patterns)
            elif isinstance(pattern, URLPattern):
                yield pattern

    exempt = {
        pattern.name
        for pattern in walk(api_urls.urlpatterns)
        if getattr(pattern.callback, "csrf_exempt", False)
    }

    assert exempt == {"personalize"}


# ---------------------------------------------------------------------------
# The attack in the report, end to end
# ---------------------------------------------------------------------------


def _everything_the_attack_could_touch(page):
    page.refresh_from_db()
    return {
        "page": (
            page.title,
            page.status,
            page.meta_title,
            page.published_at,
            page.preview_thumbnail.name,
        ),
        "elements": list(
            Element.objects.order_by("pk").values_list(
                "pk", "name", "order", "content", "parent_element"
            )
        ),
        "versions": list(
            PageVersion.objects.filter(page=page)
            .order_by("pk")
            .values_list("pk", "is_published", "is_current_draft", "content_snapshot")
        ),
        "publishes": list(
            PagePublishHistory.objects.filter(page=page).values_list("pk", flat=True)
        ),
        "rule_groups": list(RuleGroup.objects.order_by("pk").values_list("pk", "name")),
        "rules": list(VisibilityRule.objects.order_by("pk").values_list("pk", "name")),
    }


@pytest.mark.parametrize("encoding", ["text/plain", "form"])
def test_a_tokenless_post_from_another_page_on_the_site_changes_nothing_on_a_published_page(
    merchant_browser, builder_csrf_token, store, encoding
):
    """The merchant is signed in with the builder open in another tab, so the
    browser attaches the session and CSRF cookies. The attacker's page can make
    the browser POST a text/plain or form body, but cannot read the token."""
    before = _everything_the_attack_could_touch(store.page)
    attacks = [write for write in WRITES if write.method == "POST"]
    assert {write.route for write in attacks} >= {"elements", "reorder_elements", "publish"}

    statuses = {
        write.label: _send_write(merchant_browser, write, store, encoding=encoding).status_code
        for write in attacks
    }

    assert set(statuses.values()) == {403}, statuses
    assert _everything_the_attack_could_touch(store.page) == before

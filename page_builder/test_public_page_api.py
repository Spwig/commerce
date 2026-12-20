"""The public page API (/api/page-builder/public/...) the headless SDK reads pages from.

It used to answer 500 for any page with elements (it read ``Element.children`` and
``visibility_config``, neither of which exists), and it did not apply visibility
rules at all.
"""

import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import Client

from page_builder import api_views
from page_builder.models import Element, Page
from visibility.models import RuleGroup, RuleGroupMember, VisibilityRule

pytestmark = pytest.mark.django_db

PUBLIC_PAGE = "/api/page-builder/public/{slug}/"
PAGE_BY_TYPE = "/api/page-builder/public/type/{page_type}/"


@pytest.fixture(autouse=True)
def _fresh_cache():
    cache.clear()  # visibility rule results are cached across requests
    yield
    cache.clear()


@pytest.fixture
def page(db):
    return Page.objects.create(
        title="About us", slug="about-us", page_type="about", status="published"
    )


def _element(page, name, *, parent=None, order=0, **fields):
    return Element.objects.create(
        page=page,
        parent_element=parent,
        name=name,
        element_type=fields.pop("element_type", "text"),
        content=fields.pop("content", {"text": name}),
        order=order,
        **fields,
    )


def _gate(element, rule_type, value, operator="equals"):
    rule = VisibilityRule.objects.create(
        name=f"{rule_type} {value}", rule_type=rule_type, operator=operator, value=value
    )
    group = RuleGroup.objects.create(name=f"gate {rule_type}", logic_operator="OR")
    RuleGroupMember.objects.create(rule_group=group, rule=rule, order=0)
    element.visibility_rules.add(group)


def _names(elements):
    """Element names in the response tree, depth first."""
    found = []
    for element in elements or []:
        found.append(element["name"])
        found.extend(_names(element["children"]))
    return found


def _public_page(client, slug="about-us"):
    response = client.get(PUBLIC_PAGE.format(slug=slug))
    assert response.status_code == 200, response.content
    return response


def test_a_published_page_returns_its_nested_elements(page):
    container = _element(page, "Container", element_type="container")
    _element(page, "Inside first", parent=container, order=0)
    _element(page, "Inside second", parent=container, order=1)
    _element(page, "After", order=1)

    data = _public_page(Client()).json()["data"]

    top = data["elements"]
    assert [element["name"] for element in top] == ["Container", "After"]
    assert [child["name"] for child in top[0]["children"]] == ["Inside first", "Inside second"]
    assert top[1]["children"] is None


def test_the_page_by_type_endpoint_returns_the_nested_elements_too(page):
    container = _element(page, "Container", element_type="container")
    _element(page, "Inside", parent=container)

    response = Client().get(PAGE_BY_TYPE.format(page_type="about"))

    assert response.status_code == 200, response.content
    assert _names(response.json()["data"]["elements"]) == ["Container", "Inside"]


def test_an_element_carries_its_layout_and_no_visibility_rules(page):
    element = _element(page, "Banner", column_span=6, show_on_mobile=False)
    _gate(element, "user_logged_in", True, operator="is_true")
    member = get_user_model().objects.create_user("member", "m@customer.test.invalid", "pw-12345")
    client = Client()
    client.force_login(member, backend="django.contrib.auth.backends.ModelBackend")

    (banner,) = _public_page(client).json()["data"]["elements"]

    assert banner["layout"]["column_span"] == 6
    assert banner["responsive_config"]["show_on_mobile"] is False
    assert "visibility_config" not in banner
    assert "visibility_rules" not in banner


def test_a_members_only_element_is_left_out_for_an_anonymous_visitor(page):
    members_only = _element(page, "Members only", order=0)
    _gate(members_only, "user_logged_in", True, operator="is_true")
    _element(page, "For everyone", order=1)

    response = _public_page(Client())

    assert _names(response.json()["data"]["elements"]) == ["For everyone"]
    # The answer depends on who asks: never from a shared cache.
    assert "no-store" in response["Cache-Control"]
    assert "private" in response["Cache-Control"]


def test_a_members_only_element_is_shown_to_a_signed_in_visitor(page):
    members_only = _element(page, "Members only")
    _gate(members_only, "user_logged_in", True, operator="is_true")
    member = get_user_model().objects.create_user("member", "m@customer.test.invalid", "pw-12345")
    client = Client()
    client.force_login(member, backend="django.contrib.auth.backends.ModelBackend")

    assert _names(_public_page(client).json()["data"]["elements"]) == ["Members only"]


def test_a_region_restricted_element_is_left_out_for_a_visitor_from_elsewhere(page):
    nz_only = _element(page, "NZ only", order=0)
    _gate(nz_only, "geo_country", "NZ")
    _element(page, "For everyone", order=1)

    response = _public_page(Client())

    assert _names(response.json()["data"]["elements"]) == ["For everyone"]


def test_a_hidden_container_takes_its_children_with_it(page):
    container = _element(page, "Members area", element_type="container")
    _gate(container, "user_logged_in", True, operator="is_true")
    _element(page, "Member content", parent=container)

    assert _names(_public_page(Client()).json()["data"]["elements"]) == []


def test_inactive_elements_are_left_out(page):
    _element(page, "Switched off", order=0, is_active=False)
    container = _element(page, "Container", element_type="container", order=1)
    _element(page, "Inactive child", parent=container, order=0, is_active=False)
    _element(page, "Active child", parent=container, order=1)
    off_container = _element(
        page, "Off container", element_type="container", order=2, is_active=False
    )
    _element(page, "Child of an inactive container", parent=off_container)

    assert _names(_public_page(Client()).json()["data"]["elements"]) == [
        "Container",
        "Active child",
    ]


def test_a_page_without_visibility_rules_stays_cacheable(page):
    _element(page, "Plain")

    response = _public_page(Client())

    assert "no-store" not in response.get("Cache-Control", "")


def test_a_failure_answers_with_a_generic_message(page, monkeypatch):
    def broken(*args, **kwargs):
        raise RuntimeError("database password is hunter2")

    monkeypatch.setattr(api_views, "_visible_elements", broken)

    for url in (PUBLIC_PAGE.format(slug="about-us"), PAGE_BY_TYPE.format(page_type="about")):
        response = Client().get(url)
        assert response.status_code == 500
        assert "hunter2" not in response.content.decode()
        assert response.json()["error"] == "Could not load the page."


# --- Page-level access: the same on both endpoints ------------------------------------


def _signed_in_client():
    member = get_user_model().objects.create_user(
        "signed-in", "signed-in@customer.test.invalid", "pw-12345"
    )
    client = Client()
    client.force_login(member, backend="django.contrib.auth.backends.ModelBackend")
    return client


@pytest.mark.parametrize("is_default", [True, False])
def test_a_sign_in_only_page_is_refused_to_anonymous_callers_by_type(page, is_default):
    # Whether it is the type's default page or the fallback (first published) one.
    page.requires_auth = True
    page.is_default_for_type = is_default
    page.save()
    _element(page, "Private content")

    response = Client().get(PAGE_BY_TYPE.format(page_type="about"))

    assert response.status_code == 401
    assert "Private content" not in response.content.decode()


def test_a_sign_in_only_page_is_refused_to_anonymous_callers_by_slug(page):
    page.requires_auth = True
    page.save()
    _element(page, "Private content")

    response = Client().get(PUBLIC_PAGE.format(slug="about-us"))

    assert response.status_code == 401
    assert "Private content" not in response.content.decode()


@pytest.mark.parametrize(
    "url", [PUBLIC_PAGE.format(slug="about-us"), PAGE_BY_TYPE.format(page_type="about")]
)
def test_a_sign_in_only_page_is_served_privately_to_a_signed_in_caller(page, url):
    page.requires_auth = True
    page.is_default_for_type = True
    page.save()
    _element(page, "Private content")

    response = _signed_in_client().get(url)

    assert response.status_code == 200
    assert _names(response.json()["data"]["elements"]) == ["Private content"]
    assert "no-store" in response["Cache-Control"]
    assert "private" in response["Cache-Control"]


def test_an_unpublished_page_is_refused_by_the_shared_page_check(page, rf):
    from django.contrib.auth.models import AnonymousUser

    page.status = "draft"
    page.save()
    request = rf.get("/")
    request.user = AnonymousUser()

    refusal = api_views._public_page_refusal(page, request)

    assert refusal is not None and refusal.status_code == 404


# --- The page's social-sharing image ---------------------------------------------------


@pytest.mark.parametrize(
    "url", [PUBLIC_PAGE.format(slug="about-us"), PAGE_BY_TYPE.format(page_type="about")]
)
def test_a_page_with_a_sharing_image_returns_its_absolute_url(page, settings, tmp_path, url):
    from tests.factories import MediaAssetFactory

    settings.MEDIA_ROOT = str(tmp_path)
    image = MediaAssetFactory()
    page.og_image = image
    page.save()

    response = Client().get(url)

    assert response.status_code == 200, response.content
    og_image = response.json()["data"]["seo"]["og_image"]
    assert og_image.startswith("http://testserver/")
    assert og_image.endswith(image.original_file.url)


# --- Element links ---------------------------------------------------------------------


@pytest.mark.parametrize(
    "link_url,expected",
    [
        ("https://shop.example.invalid/sale/", "https://shop.example.invalid/sale/"),
        ("/en/page/sale/", "/en/page/sale/"),
        ("javascript:alert(document.cookie)", None),
        ("data:text/html,<script>alert(1)</script>", None),
    ],
)
def test_an_element_link_is_returned_only_when_it_is_safe(page, link_url, expected):
    _element(page, "Linked", link_url=link_url, link_target="_blank")

    (linked,) = _public_page(Client()).json()["data"]["elements"]

    if expected is None:
        assert linked["link"] is None
    else:
        assert linked["link"] == {"url": expected, "target": "_blank"}


# --- The legal pages list --------------------------------------------------------------

LEGAL_PAGES = "/api/page-builder/public/legal/"


def _legal_slugs(client):
    response = client.get(LEGAL_PAGES)
    assert response.status_code == 200, response.content
    return {row["slug"] for row in response.json()["data"]["pages"]}


def test_a_sign_in_only_legal_page_is_not_listed_to_anonymous_callers(db):
    Page.objects.create(title="Privacy", slug="privacy", page_type="custom", status="published")
    Page.objects.create(
        title="Staff terms",
        slug="terms",
        page_type="custom",
        status="published",
        requires_auth=True,
    )

    assert _legal_slugs(Client()) == {"privacy"}
    assert _legal_slugs(_signed_in_client()) == {"privacy", "terms"}


def test_the_legal_pages_list_answers_a_failure_with_a_generic_message(db, monkeypatch):
    def broken(*args, **kwargs):
        raise RuntimeError("database password is hunter2")

    monkeypatch.setattr(api_views.Page.objects, "filter", broken)

    response = Client().get(LEGAL_PAGES)

    assert response.status_code == 500
    assert "hunter2" not in response.content.decode()
    assert response.json()["error"] == "Could not load the legal pages."


# --- Cost: one load per page, a short cache, a per-address limit ----------------------


def _queries_to_build(page, rf):
    from django.contrib.auth.models import AnonymousUser
    from django.db import connection
    from django.test.utils import CaptureQueriesContext

    request = rf.get("/")
    request.user = AnonymousUser()
    with CaptureQueriesContext(connection) as queries:
        api_views._build_visible_elements(page, request)
    return len(queries)


def _nested_elements(page, count):
    container = _element(page, "Container", element_type="container")
    for index in range(count):
        _element(page, f"Child {index}", parent=container, order=index)


def test_building_the_tree_takes_the_same_queries_for_a_small_and_a_large_page(rf):
    small = Page.objects.create(title="Small", slug="small", page_type="custom", status="published")
    large = Page.objects.create(title="Large", slug="large", page_type="custom", status="published")
    _nested_elements(small, 2)
    _nested_elements(large, 20)

    assert _queries_to_build(small, rf) == _queries_to_build(large, rf) <= 2


def test_a_page_without_visibility_rules_is_built_once_and_reused(page, monkeypatch):
    _element(page, "Plain")
    builds = []
    build = api_views._build_visible_elements
    monkeypatch.setattr(
        api_views,
        "_build_visible_elements",
        lambda *args: builds.append(1) or build(*args),
    )

    first = _public_page(Client()).json()["data"]["elements"]
    second = _public_page(Client()).json()["data"]["elements"]

    assert first == second
    assert len(builds) == 1


def test_a_page_with_visibility_rules_is_built_for_every_visitor(page, monkeypatch):
    gated = _element(page, "Members only")
    _gate(gated, "user_logged_in", True, operator="is_true")
    builds = []
    build = api_views._build_visible_elements
    monkeypatch.setattr(
        api_views,
        "_build_visible_elements",
        lambda *args: builds.append(1) or build(*args),
    )

    assert _names(_public_page(Client()).json()["data"]["elements"]) == []
    assert _names(_public_page(_signed_in_client()).json()["data"]["elements"]) == ["Members only"]
    assert len(builds) == 2


@pytest.mark.parametrize(
    "url",
    [
        PUBLIC_PAGE.format(slug="about-us"),
        PAGE_BY_TYPE.format(page_type="about"),
        "/api/page-builder/public/legal/",
    ],
)
def test_one_address_is_limited_on_the_public_page_api(page, settings, url):
    settings.PUBLIC_PAGE_API_RATE = "2/m"
    client = Client()

    statuses = [client.get(url).status_code for _ in range(3)]

    assert statuses == [200, 200, 429]


# --- The cached tree never outlives a change to the page --------------------------------


def _cached_then(page, change):
    """Warm the cache with the page as it is, apply ``change``, and fetch it again."""
    first = _names(_public_page(Client()).json()["data"]["elements"])
    change()
    return first, _names(_public_page(Client()).json()["data"]["elements"])


def _members_only_group():
    """An existing members-only rule group (created before the page is cached)."""
    rule = VisibilityRule.objects.create(
        name="signed in", rule_type="user_logged_in", operator="is_true", value=True
    )
    group = RuleGroup.objects.create(name="members", logic_operator="OR")
    RuleGroupMember.objects.create(rule_group=group, rule=rule, order=0)
    return group


def test_adding_a_members_only_rule_hides_the_element_on_the_very_next_request(page):
    element = _element(page, "Soon members only")
    group = _members_only_group()

    before, after = _cached_then(page, lambda: element.visibility_rules.add(group))

    assert (before, after) == (["Soon members only"], [])


def test_linking_a_rule_group_from_its_side_hides_the_element_on_the_next_request(page):
    element = _element(page, "Soon members only")
    group = _members_only_group()

    before, after = _cached_then(page, lambda: group.elements.add(element))

    assert (before, after) == (["Soon members only"], [])


def test_switching_an_element_off_or_deleting_it_shows_on_the_next_request(page):
    switched_off = _element(page, "Switched off", order=0)
    deleted = _element(page, "Deleted", order=1)
    _element(page, "Stays", order=2)

    def change():
        switched_off.is_active = False
        switched_off.save()
        deleted.delete()

    before, after = _cached_then(page, change)

    assert (before, after) == (["Switched off", "Deleted", "Stays"], ["Stays"])


def test_saving_the_page_drops_its_cached_tree(page, monkeypatch):
    _element(page, "Plain")
    builds = []
    build = api_views._build_visible_elements
    monkeypatch.setattr(
        api_views,
        "_build_visible_elements",
        lambda *args: builds.append(1) or build(*args),
    )

    _public_page(Client())
    page.title = "About us, renamed"
    page.save()
    _public_page(Client())

    assert len(builds) == 2

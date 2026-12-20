"""Elements hidden by visibility rules stay hidden for visitors on any path.

The page builder shows every element, hidden ones included, so the merchant can
edit them. That "builder mode" was switched on by any request path containing
``/visual-builder/`` or ``/admin/page_builder/builder/``, so a visitor saw
region-restricted and members-only elements at ``/en/visual-builder/`` while the
maintenance page was up (it renders for any path), or on a page whose slug was
``visual-builder``. Only the builder's own route, opened by staff who may work on
page content, may show them now.
"""

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.core.cache import cache
from django.template import Context
from django.test import RequestFactory
from django.urls import resolve, reverse

from core.middleware.maintenance import MAINTENANCE_CACHE_KEY
from page_builder.models import Element, Page
from page_builder.templatetags.element_tags import render_element
from visibility.models import RuleGroup, RuleGroupMember, VisibilityRule

pytestmark = pytest.mark.django_db

FOR_EVERYONE = "SHOWN-TO-EVERY-VISITOR"
NZ_ONLY = "ONLY-FOR-NEW-ZEALAND-VISITORS"
MEMBERS_ONLY = "ONLY-FOR-SIGNED-IN-MEMBERS"


def _restrict(element, rule_type, value, operator):
    rule = VisibilityRule.objects.create(
        name=f"{rule_type} {operator} {value}",
        rule_type=rule_type,
        operator=operator,
        value=value,
    )
    group = RuleGroup.objects.create(name=f"group for {element.name}", logic_operator="OR")
    RuleGroupMember.objects.create(rule_group=group, rule=rule, order=0)
    element.visibility_rules.add(group)


def _text(page, name, text, order):
    return Element.objects.create(
        page=page, name=name, element_type="text", content={"text": text}, order=order
    )


@pytest.fixture
def default_market(db):
    """The store's only market; visitors are never in New Zealand."""
    from catalog.models import SalesRegion

    cache.clear()  # market slugs and visibility decisions are cached
    region = SalesRegion.objects.create(
        name="Global", code="GLB", default_currency="USD", priority=100
    )
    yield region
    cache.clear()


def _page_with_hidden_elements(slug):
    page = Page.objects.create(title="Gate page", slug=slug, page_type="page", status="published")
    _text(page, "for everyone", FOR_EVERYONE, 0)
    _restrict(_text(page, "nz only", NZ_ONLY, 1), "geo_region", "NZ", "equals")
    _restrict(_text(page, "members only", MEMBERS_ONLY, 2), "user_logged_in", True, "is_true")
    return page


@pytest.fixture
def maintenance_page(default_market, site_settings, settings):
    page = _page_with_hidden_elements("back-soon-gates")
    site_settings.maintenance_page_id = page.pk
    site_settings.save()
    settings.MAINTENANCE_MODE_OVERRIDE = True
    cache.delete(MAINTENANCE_CACHE_KEY)
    yield page
    cache.delete(MAINTENANCE_CACHE_KEY)


def _assert_only_the_open_element_is_shown(body):
    assert FOR_EVERYONE in body  # the page really rendered its elements
    assert NZ_ONLY not in body
    assert MEMBERS_ONLY not in body


@pytest.mark.parametrize(
    "path",
    [
        "/en/",
        "/en/visual-builder/",
        "/en/visual-builder/1/",
        "/x/admin/page_builder/builder/1/",
        "/en/x/admin/page_builder/builder/1/",
    ],
)
def test_hidden_elements_stay_hidden_on_the_maintenance_page_at_any_path(
    maintenance_page, client, path
):
    response = client.get(path)

    assert response.status_code == 503
    _assert_only_the_open_element_is_shown(response.content.decode())


def test_hidden_elements_stay_hidden_on_a_page_whose_address_looks_like_the_builder(
    default_market, client
):
    _page_with_hidden_elements("visual-builder")

    response = client.get("/en/page/visual-builder/")

    assert response.status_code == 200
    _assert_only_the_open_element_is_shown(response.content.decode())


# --- The builder's own route --------------------------------------------------------
#
# The builder screen itself does not render elements on the server, so the tag is
# rendered here with the request the builder route would carry: the URL the
# resolver really maps to the builder, and the signed-in user.


def _render_on_the_builder_route(element, user, region):
    url = reverse("page_builder_admin:visual_builder", kwargs={"page_id": element.page_id})
    request = RequestFactory().get(url)
    request.resolver_match = resolve(url)
    request.user = user
    request.session = {}
    request.sales_region = region
    request.market_slug = None
    return render_element(Context({"request": request}), element)


@pytest.fixture
def nz_only_element(default_market):
    page = _page_with_hidden_elements("builder-gates")
    return page.elements.get(name="nz only")


def test_the_builder_shows_hidden_elements_to_staff_who_may_work_on_content(
    nz_only_element, default_market, staff_member
):
    editor = staff_member("content-editor", {"content": "view"})

    result = _render_on_the_builder_route(nz_only_element, editor, default_market)

    assert NZ_ONLY in result["rendered_content"]


def test_the_builder_shows_hidden_elements_to_the_owner(nz_only_element, default_market, owner):
    result = _render_on_the_builder_route(nz_only_element, owner, default_market)

    assert NZ_ONLY in result["rendered_content"]


def test_the_builder_route_keeps_elements_hidden_from_staff_without_content_access(
    nz_only_element, default_market, staff_member
):
    orders_clerk = staff_member("orders-clerk", {"orders": "full"})

    result = _render_on_the_builder_route(nz_only_element, orders_clerk, default_market)

    assert result == {"hidden": True}


@pytest.mark.parametrize("who", ["visitor", "customer"])
def test_the_builder_route_keeps_elements_hidden_from_visitors_and_customers(
    nz_only_element, default_market, who
):
    if who == "visitor":
        user = AnonymousUser()
    else:
        user = get_user_model().objects.create_user(
            "gates-customer", "gates-customer@example.invalid", "not-a-real-password"
        )

    result = _render_on_the_builder_route(nz_only_element, user, default_market)

    assert result == {"hidden": True}


def test_staff_who_may_work_on_content_see_the_rules_applied_outside_the_builder(
    nz_only_element, default_market, staff_member
):
    editor = staff_member("content-editor", {"content": "view"})
    request = RequestFactory().get("/en/visual-builder/")
    request.resolver_match = None
    request.user = editor
    request.session = {}
    request.sales_region = default_market
    request.market_slug = None

    result = render_element(Context({"request": request}), nz_only_element)

    assert result == {"hidden": True}

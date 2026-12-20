"""The page builder's API is gated on the Content category.

``staff_required_api`` used to accept Content or Design, so staff with only the
Design category could publish and revert pages, change page settings (status,
sign-in, slug) and edit visibility rule groups and rules. The builder page
itself needs Content. The API now does too: "view" to read, "full" to change.
"""

import json

import pytest
from django.test import Client
from django.urls import reverse

from page_builder.models import Page
from visibility.models import RuleGroup, VisibilityRule

pytestmark = pytest.mark.django_db

MODEL_BACKEND = "django.contrib.auth.backends.ModelBackend"


@pytest.fixture
def page():
    page = Page.objects.create(title="Spring sale", slug="spring-sale", status="draft")
    page.get_draft_version().create_snapshot()
    return page


@pytest.fixture
def rules():
    group = RuleGroup.objects.create(name="Shoppers in NZ", logic_operator="AND")
    rule = VisibilityRule.objects.create(
        name="In NZ", rule_type="geo_country", operator="equals", value={"value": "NZ"}
    )
    return group, rule


def _client(user):
    client = Client()
    client.force_login(user, backend=MODEL_BACKEND)
    return client


def _writes(page, rules):
    group, rule = rules
    version = page.get_draft_version()
    return [
        ("publish", "POST", reverse("page_builder_api:publish", args=[page.pk]), {}),
        ("revert", "POST", reverse("page_builder_api:revert", args=[page.pk, version.pk]), {}),
        (
            "page settings",
            "PATCH",
            reverse("page_builder_api:update_page_settings", args=[page.pk]),
            {"requires_auth": False, "slug": "moved"},
        ),
        (
            "create element",
            "POST",
            reverse("page_builder_api:elements"),
            {"page_id": page.pk, "element_type": "text"},
        ),
        ("create rule group", "POST", reverse("page_builder_api:rule_groups"), {"name": "New"}),
        (
            "edit rule group",
            "PATCH",
            reverse("page_builder_api:rule_group_detail", args=[group.pk]),
            {"name": "Renamed"},
        ),
        (
            "create rule",
            "POST",
            reverse("page_builder_api:rules"),
            {"name": "New rule", "rule_type": "geo_country"},
        ),
        (
            "edit rule",
            "PATCH",
            reverse("page_builder_api:rule_detail", args=[rule.pk]),
            {"name": "Renamed rule"},
        ),
    ]


def _send(client, method, url, body):
    return client.generic(method, url, json.dumps(body), content_type="application/json")


def test_design_only_staff_can_change_nothing_in_the_page_builder(staff_with_role, page, rules):
    client = _client(staff_with_role("designer", {"design": "full"}))

    statuses = {
        label: _send(client, m, url, b).status_code for label, m, url, b in _writes(page, rules)
    }

    assert set(statuses.values()) == {403}, statuses
    page.refresh_from_db()
    assert (page.status, page.slug) == ("draft", "spring-sale")
    assert RuleGroup.objects.get(pk=rules[0].pk).name == "Shoppers in NZ"


def test_design_only_staff_cannot_read_the_page_builder_either(staff_with_role, page):
    client = _client(staff_with_role("designer", {"design": "full"}))

    assert client.get(reverse("page_builder_api:page_data", args=[page.pk])).status_code == 403
    assert client.get(reverse("page_builder_api:rule_groups")).status_code == 403


def test_content_view_staff_can_read_but_not_change(staff_with_role, page, rules):
    client = _client(staff_with_role("reader", {"content": "view"}))

    assert client.get(reverse("page_builder_api:page_data", args=[page.pk])).status_code == 200
    assert client.get(reverse("page_builder_api:rule_groups")).status_code == 200
    for label, method, url, body in _writes(page, rules):
        assert _send(client, method, url, body).status_code == 403, label


@pytest.mark.parametrize("index", range(8), ids=lambda i: f"write-{i}")
def test_content_staff_can_make_each_change(staff_with_role, page, rules, index):
    client = _client(staff_with_role("editor", {"content": "full"}))
    label, method, url, body = _writes(page, rules)[index]

    assert _send(client, method, url, body).status_code == 200, label

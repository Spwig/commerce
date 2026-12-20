"""A revert tells the merchant everything it changed about who can see the page.

Besides elements restored hidden because their rules couldn't be recovered, the
revert response now lists:

- elements restored hidden because the builder no longer knows their type;
- elements whose rules were taken from the page as it is now, because the
  version predates recorded rules;
- whether the page stopped requiring customers to sign in.

The builder shows the message in a dialog whenever any of these is set.
"""

import json

import pytest
from django.urls import reverse

from page_builder.models import Element, Page
from visibility.models import RuleGroup, RuleGroupMember, VisibilityRule

pytestmark = pytest.mark.django_db


@pytest.fixture
def members_only():
    group = RuleGroup.objects.create(name="Members only", logic_operator="AND")
    rule = VisibilityRule.objects.create(
        name="Signed in", rule_type="user_logged_in", operator="equals", value={"value": True}
    )
    RuleGroupMember.objects.create(rule_group=group, rule=rule, order=0)
    return group


@pytest.fixture
def page(members_only):
    page = Page.objects.create(title="Member deals", slug="member-deals", status="published")
    Element.objects.create(page=page, element_type="heading", name="Welcome", order=0)
    vault = Element.objects.create(page=page, element_type="container", name="Vault", order=1)
    vault.visibility_rules.add(members_only)
    page.get_draft_version().create_snapshot()
    return page


def _revert(client, token, page, version):
    response = client.post(
        reverse("page_builder_api:revert", args=[page.pk, version.pk]),
        "{}",
        content_type="application/json",
        headers={"X-CSRFToken": token},
    )
    assert response.status_code == 200, response.content
    return response.json()


def _edit_snapshot(version, change):
    snapshot = version.content_snapshot
    change(snapshot)
    version.content_snapshot = json.loads(json.dumps(snapshot))
    version.save(update_fields=["content_snapshot"])


def test_a_plain_revert_reports_nothing(merchant_browser, builder_csrf_token, page):
    body = _revert(merchant_browser, builder_csrf_token, page, page.get_draft_version())

    assert body["hidden_elements"] == []
    assert body["hidden_unknown_type"] == []
    assert body["rules_from_current_page"] == []
    assert body["sign_in_no_longer_required"] is False


def test_rules_taken_from_the_current_page_are_reported(
    merchant_browser, builder_csrf_token, page, members_only
):
    version = page.get_draft_version()

    def strip_rules(snapshot):
        for element in snapshot["elements"]:
            element.pop("visibility_rules", None)

    _edit_snapshot(version, strip_rules)

    body = _revert(merchant_browser, builder_csrf_token, page, version)

    assert body["rules_from_current_page"] == ["Vault"]
    assert "Vault" in body["message"]
    assert list(Element.objects.get(page=page, name="Vault").visibility_rules.all()) == [
        members_only
    ]


def test_an_element_of_an_unknown_type_comes_back_hidden_and_is_reported(
    merchant_browser, builder_csrf_token, page
):
    version = page.get_draft_version()

    def retype(snapshot):
        snapshot["elements"][0]["element_type"] = "retired_widget"

    _edit_snapshot(version, retype)

    body = _revert(merchant_browser, builder_csrf_token, page, version)

    assert body["hidden_unknown_type"] == ["Welcome"]
    assert body["hidden_elements"] == ["Welcome"]
    assert "Welcome" in body["message"]
    assert not Element.objects.get(page=page, name="Welcome").is_active


def test_dropping_the_sign_in_requirement_is_reported(merchant_browser, builder_csrf_token, page):
    version = page.get_draft_version()  # recorded while sign-in was not required
    Page.objects.filter(pk=page.pk).update(requires_auth=True)

    body = _revert(merchant_browser, builder_csrf_token, page, version)

    page.refresh_from_db()
    assert page.requires_auth is False
    assert body["sign_in_no_longer_required"] is True
    assert "sign in" in body["message"]


def test_keeping_the_sign_in_requirement_is_not_reported(
    merchant_browser, builder_csrf_token, page
):
    Page.objects.filter(pk=page.pk).update(requires_auth=True)
    page.refresh_from_db()
    version = page.get_draft_version()
    version.create_snapshot()

    body = _revert(merchant_browser, builder_csrf_token, page, version)

    assert body["sign_in_no_longer_required"] is False

"""Reverting a page never turns members-only content public.

A page version's snapshot left out each element's visibility rule groups, and
restoring it deleted the elements and recreated them without any. A members-only
container holding member voucher codes, reverted to fix a typo, came back shown
to everyone. Snapshots now record the rule groups and restore puts them back.

A snapshot taken before that gives the restored element the rules of the same
element on the page now. When that element is gone, or a recorded rule group has
since been deleted, the element comes back hidden and the merchant is told.
"""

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
    """A live page: a public heading and a members-only container of voucher codes."""
    page = Page.objects.create(title="Member deals", slug="member-deals", status="published")
    Element.objects.create(page=page, element_type="heading", name="Welcome", order=0)
    vault = Element.objects.create(
        page=page,
        element_type="container",
        name="Member vouchers",
        order=1,
        content={"text": "MEMBERS-ONLY-CODE"},
    )
    vault.visibility_rules.add(members_only)
    page.get_draft_version().create_snapshot()
    return page


def _vault(page):
    return Element.objects.get(page=page, name="Member vouchers")


def _revert(client, token, page, version):
    """Revert as the builder does: a JSON POST with the CSRF token."""
    return client.post(
        reverse("page_builder_api:revert", args=[page.pk, version.pk]),
        "{}",
        content_type="application/json",
        headers={"X-CSRFToken": token},
    )


def _strip_recorded_rules(version):
    """Make ``version`` look like a snapshot taken before rules were recorded."""

    def strip(elements):
        for element in elements:
            element.pop("visibility_rules", None)
            strip(element.get("children", []))

    strip(version.content_snapshot["elements"])
    version.save(update_fields=["content_snapshot"])


def test_a_snapshot_records_each_elements_rule_groups(page, members_only):
    snapshot = page.get_draft_version().content_snapshot

    recorded = {element["name"]: element["visibility_rules"] for element in snapshot["elements"]}
    assert recorded == {"Welcome": [], "Member vouchers": [members_only.pk]}


def test_reverting_keeps_a_members_only_element_members_only(
    merchant_browser, builder_csrf_token, page, members_only
):
    version = page.get_draft_version()
    Element.objects.filter(pk=_vault(page).pk).update(content={"text": "MEMBERS-0NLY-CODE"})

    response = _revert(merchant_browser, builder_csrf_token, page, version)

    assert response.status_code == 200, response.content
    assert response.json()["hidden_elements"] == []
    vault = _vault(page)
    assert vault.is_active
    assert list(vault.visibility_rules.all()) == [members_only]
    assert not Element.objects.get(page=page, name="Welcome").visibility_rules.exists()


def test_reverting_twice_still_keeps_the_rules(merchant, page, members_only):
    version = page.get_draft_version()

    page.revert_to_version(version.pk, user=merchant)
    page.revert_to_version(version.pk, user=merchant)

    assert list(_vault(page).visibility_rules.all()) == [members_only]


def test_an_old_snapshot_takes_the_rules_of_the_element_still_on_the_page(
    merchant, page, members_only
):
    version = page.get_draft_version()
    _strip_recorded_rules(version)

    new_draft = page.revert_to_version(version.pk, user=merchant)

    assert new_draft.hidden_on_restore == []
    vault = _vault(page)
    assert vault.is_active
    assert list(vault.visibility_rules.all()) == [members_only]


def test_an_old_snapshot_restores_an_element_it_cannot_match_hidden_and_says_so(
    merchant_browser, builder_csrf_token, page
):
    version = page.get_draft_version()
    _strip_recorded_rules(version)
    _vault(page).delete()  # its rules are now unknown

    response = _revert(merchant_browser, builder_csrf_token, page, version)

    assert response.status_code == 200, response.content
    body = response.json()
    assert body["hidden_elements"] == ["Member vouchers"]
    assert "Member vouchers" in body["message"]
    assert not _vault(page).is_active


def test_an_element_whose_rule_group_was_deleted_comes_back_hidden(merchant, page, members_only):
    version = page.get_draft_version()
    members_only.delete()

    new_draft = page.revert_to_version(version.pk, user=merchant)

    assert new_draft.hidden_on_restore == ["Member vouchers"]
    assert not _vault(page).is_active
    assert Element.objects.get(page=page, name="Welcome").is_active


def test_nested_elements_keep_their_rules(merchant, members_only):
    page = Page.objects.create(title="Nested", slug="nested", status="published")
    outer = Element.objects.create(page=page, element_type="container", name="Outer", order=0)
    inner = Element.objects.create(
        page=page, parent_element=outer, element_type="text", name="Inner", order=0
    )
    inner.visibility_rules.add(members_only)
    version = page.get_draft_version()
    version.create_snapshot()

    page.revert_to_version(version.pk, user=merchant)

    restored = Element.objects.get(name="Inner", parent_element__page=page)
    assert restored.is_active
    assert list(restored.visibility_rules.all()) == [members_only]


def test_a_failed_revert_leaves_the_page_as_it_was(merchant, page, members_only, monkeypatch):
    version = page.get_draft_version()

    def broken_draft(*args, **kwargs):
        raise RuntimeError("draft could not be written")

    monkeypatch.setattr(Page, "create_draft_version", broken_draft)
    with pytest.raises(RuntimeError):
        page.revert_to_version(version.pk, user=merchant)

    assert list(_vault(page).visibility_rules.all()) == [members_only]

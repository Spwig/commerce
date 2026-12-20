"""Syncing pages keeps who may see each element.

The page sync left out each element's visibility rule groups and recreated the
elements without them, so a members-only element arrived public. The export now
names each element's rule groups and the import attaches the groups of the same
name. An element whose group does not exist on the receiving store, or has a
name more than one group shares, arrives hidden, with a warning in the result.
"""

import json

import pytest

from migration.sync.serializers.page_content import PageContentSerializer
from page_builder.models import Element, Page
from visibility.models import RuleGroup

pytestmark = pytest.mark.django_db


def _members_page(group):
    page = Page.objects.create(title="Member deals", slug="member-deals", status="published")
    Element.objects.create(page=page, element_type="heading", name="Welcome", order=0)
    outer = Element.objects.create(page=page, element_type="container", name="Vault", order=1)
    inner = Element.objects.create(
        page=page, parent_element=outer, element_type="text", name="Codes", order=0
    )
    outer.visibility_rules.add(group)
    inner.visibility_rules.add(group)
    return page


def _exported_page(slug):
    """Export as the sending store would, through JSON as the sync transport does."""
    export = json.loads(json.dumps(PageContentSerializer().export(), default=str))
    pages = [item for item in export["items"] if item.get("slug") == slug]
    return {"category": "page_content", "items": pages, "files": {}}


def _element(page, name):
    return Element.objects.get(page=page, name=name)


def test_a_sync_round_trip_keeps_the_rule_groups():
    group = RuleGroup.objects.create(name="Members only", logic_operator="AND")
    page = _members_page(group)
    payload = _exported_page("member-deals")
    page.delete()

    result = PageContentSerializer().import_data(payload)

    assert result["failed"] == 0, result["errors"]
    assert result["warnings"] == []
    page = Page.objects.get(slug="member-deals")
    for name in ("Vault", "Codes"):
        element = _element(page, name)
        assert element.is_active
        assert list(element.visibility_rules.all()) == [group]
    assert not _element(page, "Welcome").visibility_rules.exists()


def test_the_export_names_the_rule_groups():
    group = RuleGroup.objects.create(name="Members only", logic_operator="AND")
    _members_page(group)

    elements = _exported_page("member-deals")["items"][0]["_elements"]

    assert {e["name"]: e["_visibility_rule_groups"] for e in elements} == {
        "Welcome": [],
        "Vault": ["Members only"],
        "Codes": ["Members only"],
    }


def test_an_element_whose_rule_group_is_missing_here_arrives_hidden():
    group = RuleGroup.objects.create(name="Members only", logic_operator="AND")
    page = _members_page(group)
    payload = _exported_page("member-deals")
    page.delete()
    group.delete()  # the receiving store has no such group

    result = PageContentSerializer().import_data(payload)

    page = Page.objects.get(slug="member-deals")
    assert not _element(page, "Vault").is_active
    assert not _element(page, "Codes").is_active
    assert _element(page, "Welcome").is_active
    assert len(result["warnings"]) == 2
    assert "Members only" in result["warnings"][0]


def test_an_element_whose_rule_group_name_is_shared_arrives_hidden():
    group = RuleGroup.objects.create(name="Members only", logic_operator="AND")
    page = _members_page(group)
    payload = _exported_page("member-deals")
    page.delete()
    RuleGroup.objects.create(name="Members only", logic_operator="OR")

    PageContentSerializer().import_data(payload)

    page = Page.objects.get(slug="member-deals")
    assert not _element(page, "Vault").is_active
    assert not _element(page, "Vault").visibility_rules.exists()


def test_an_export_without_rule_groups_keeps_the_rules_already_here():
    """A sending store on an older version does not name rule groups."""
    group = RuleGroup.objects.create(name="Members only", logic_operator="AND")
    page = _members_page(group)
    payload = _exported_page("member-deals")
    for element in payload["items"][0]["_elements"]:
        del element["_visibility_rule_groups"]

    PageContentSerializer().import_data(payload)

    page = Page.objects.get(slug="member-deals")
    assert list(_element(page, "Vault").visibility_rules.all()) == [group]
    assert list(_element(page, "Codes").visibility_rules.all()) == [group]
    assert _element(page, "Vault").is_active


def test_an_export_without_rule_groups_keeps_an_element_without_rules_here_public():
    group = RuleGroup.objects.create(name="Members only", logic_operator="AND")
    page = _members_page(group)
    payload = _exported_page("member-deals")
    for element in payload["items"][0]["_elements"]:
        del element["_visibility_rule_groups"]

    result = PageContentSerializer().import_data(payload)

    page = Page.objects.get(slug="member-deals")
    assert _element(page, "Welcome").is_active
    assert not _element(page, "Welcome").visibility_rules.exists()
    assert result["warnings"] == []


def test_an_export_without_rule_groups_for_a_page_not_here_arrives_hidden():
    """Nothing on this store says who may see these elements, so none goes public."""
    group = RuleGroup.objects.create(name="Members only", logic_operator="AND")
    page = _members_page(group)
    payload = _exported_page("member-deals")
    for element in payload["items"][0]["_elements"]:
        del element["_visibility_rule_groups"]
    page.delete()

    result = PageContentSerializer().import_data(payload)

    page = Page.objects.get(slug="member-deals")
    for name in ("Welcome", "Vault", "Codes"):
        assert not _element(page, name).is_active, name
    assert len(result["warnings"]) == 3
    assert all("no visibility rules" in warning for warning in result["warnings"])

"""Announcement targeting rules are applied — in the header and in the storefront API.

An announcement can carry visibility rule groups ("only wholesale customers",
"only the French storefront"). Neither the header template tag nor the
storefront API evaluated them, so a targeted announcement was shown to
everyone and the API listed every one of them.

Pinned here:

* a rule-targeted announcement is hidden from a visitor who does not match it,
  in the header and in the API list and detail;
* it is shown to a visitor who does match;
* an announcement with no rules still shows to everyone;
* the header is shared between visitors, so an announcement aimed at a
  per-visitor audience (a customer group) is kept out of it rather than shown.
"""

import pytest
from django.contrib.auth.models import AnonymousUser, Group
from django.contrib.sessions.backends.db import SessionStore
from django.core.cache import cache
from django.test import Client, RequestFactory
from django.utils import translation

from announcements.models import Announcement
from announcements.templatetags.announcements_tags import get_active_announcements
from tests.factories import UserFactory
from visibility.models import RuleGroup, RuleGroupMember, VisibilityRule

pytestmark = pytest.mark.django_db

MODEL_BACKEND = "django.contrib.auth.backends.ModelBackend"
LIST_URL = "/api/announcements/active/"


def _detail_url(ann):
    return f"/api/announcements/{ann.pk}/detail/"


@pytest.fixture(autouse=True)
def _fresh_announcement_cache():
    """The header list is cached per language; start each test without it."""
    keys = [f"active_announcements_{code}" for code, _name in _languages()]
    keys.append("active_announcements")
    cache.delete_many(keys)
    yield
    cache.delete_many(keys)


def _languages():
    from django.conf import settings

    return settings.LANGUAGES


def _rule_group(rule_type, operator, value, name="Audience"):
    group = RuleGroup.objects.create(name=name)
    rule = VisibilityRule.objects.create(
        name=name, rule_type=rule_type, operator=operator, value=value
    )
    RuleGroupMember.objects.create(rule_group=group, rule=rule, order=0)
    return group


def _announcement(title, rule_group=None):
    ann = Announcement.objects.create(title=title, body="Body", is_enabled=True)
    if rule_group is not None:
        ann.visibility_rules.add(rule_group)
    return ann


def _wholesale_only():
    return _rule_group("user_group", "in_list", {"values": ["Wholesale"]}, name="Wholesale")


def _french_storefront_only():
    return _rule_group("selected_language", "equals", {"value": "fr"}, name="French")


def _header_titles(lang, user=None):
    """Titles the header would render for a visitor browsing in ``lang``."""
    request = RequestFactory().get("/")
    request.user = user or AnonymousUser()
    request.session = SessionStore()
    request.LANGUAGE_CODE = lang
    with translation.override(lang):
        return [ann.title for ann in get_active_announcements({"request": request})]


def _wholesale_customer():
    user = UserFactory()
    user.groups.add(Group.objects.get_or_create(name="Wholesale")[0])
    return user


def _client_for(user=None):
    client = Client()
    if user is not None:
        client.force_login(user, backend=MODEL_BACKEND)
    return client


def _listed_titles(client):
    response = client.get(LIST_URL)
    assert response.status_code == 200
    return [item["title"] for item in response.json()["announcements"]]


class TestHeaderAppliesTargetingRules:
    def test_announcement_with_no_rules_shows_to_everyone(self):
        _announcement("Free shipping this week")

        assert _header_titles("en") == ["Free shipping this week"]

    def test_targeted_announcement_is_hidden_from_a_visitor_who_does_not_match(self):
        _announcement("Livraison gratuite", _french_storefront_only())

        assert _header_titles("en") == []

    def test_targeted_announcement_is_shown_to_a_visitor_who_matches(self):
        _announcement("Livraison gratuite", _french_storefront_only())

        assert _header_titles("fr") == ["Livraison gratuite"]

    def test_per_visitor_targeted_announcement_stays_out_of_the_shared_header(self):
        # The header may be cached and served to other visitors, so a customer
        # group can't be decided there; the announcement is left out, never
        # shown to everyone. Matching customers get it from the storefront API.
        _announcement("Trade prices", _wholesale_only())

        assert _header_titles("en", user=_wholesale_customer()) == []

    def test_disabled_rule_group_no_longer_restricts_the_announcement(self):
        group = _french_storefront_only()
        group.is_active = False
        group.save(update_fields=["is_active"])
        _announcement("Livraison gratuite", group)

        assert _header_titles("en") == ["Livraison gratuite"]

    def test_rule_added_after_the_list_was_cached_applies_at_once(self):
        ann = _announcement("Livraison gratuite")
        assert _header_titles("en") == ["Livraison gratuite"]

        ann.visibility_rules.add(_french_storefront_only())

        assert _header_titles("en") == []


class TestStorefrontApiAppliesTargetingRules:
    def test_list_hides_targeted_announcement_from_a_visitor_who_does_not_match(self):
        _announcement("Everyone")
        _announcement("Trade prices", _wholesale_only())

        assert _listed_titles(_client_for()) == ["Everyone"]
        assert _listed_titles(_client_for(UserFactory())) == ["Everyone"]

    def test_list_shows_targeted_announcement_to_a_customer_who_matches(self):
        _announcement("Trade prices", _wholesale_only())

        assert _listed_titles(_client_for(_wholesale_customer())) == ["Trade prices"]

    def test_detail_is_not_found_for_a_visitor_who_does_not_match(self):
        ann = _announcement("Trade prices", _wholesale_only())

        assert _client_for().get(_detail_url(ann)).status_code == 404
        assert _client_for(UserFactory()).get(_detail_url(ann)).status_code == 404

    def test_detail_is_shown_to_a_customer_who_matches(self):
        ann = _announcement("Trade prices", _wholesale_only())

        response = _client_for(_wholesale_customer()).get(_detail_url(ann))

        assert response.status_code == 200
        assert response.json()["id"] == ann.pk

    def test_announcement_with_no_rules_is_listed_and_shown_to_everyone(self):
        ann = _announcement("Free shipping this week")

        assert _listed_titles(_client_for()) == ["Free shipping this week"]
        assert _client_for().get(_detail_url(ann)).status_code == 200

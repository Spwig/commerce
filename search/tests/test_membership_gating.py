"""Membership view-gating in the search service.

Covers the change in ``search/services/search_service.py`` that threads an
``AccessContext`` into product search and applies ``.visible_to(ctx)``:

* a ``view_blocked`` product drops out of public search / autocomplete, but a
  qualifying member still sees it;
* a non-gated product is always present;
* the autocomplete cache is segmented by membership, so a member never receives
  the cached (gated-out) public result set.

App-level test packages don't see the root ``tests/conftest.py`` autouse
fixtures, so Site / SiteSettings / SearchSettings / engine are seeded here —
mirroring ``search/tests/test_tracking.py``.
"""

from django.contrib.auth import get_user_model
from django.contrib.sites.models import Site
from django.core.cache import cache
from django.test import TestCase

from membership import pricing
from membership.models import MembershipTier, ProductMembershipPolicy
from membership.services import GrantService
from search.models import SearchEngine, SearchSettings
from search.services.search_service import SearchService

User = get_user_model()

# A distinctive token that appears in both test products' names but not in any
# factory-generated category/brand name, so only the name match drives results.
QUERY = "zephyrgate"


def _ensure_search_infra():
    Site.objects.get_or_create(pk=1, defaults={"domain": "testserver", "name": "Test"})
    from core.models import SiteSettings

    # A blank SiteSettings row fails full_clean (admin_email required) and the
    # currency middleware / visible_to would blow up, so seed it explicitly.
    if not SiteSettings.objects.filter(pk=1).exists():
        SiteSettings.objects.create(
            pk=1,
            site_name="Test Store",
            admin_email="test@test.spwig.com",
            default_currency="USD",
        )
    settings = SearchSettings.get_settings()
    settings.is_enabled = True
    settings.autocomplete_enabled = True
    settings.search_products = True
    settings.min_query_length = 2
    # Keep caching ON so the segmentation test is a genuine regression guard: a
    # non-segmented cache key would serve the member the cached public result.
    settings.cache_autocomplete_ttl = 300
    settings.cache_results_ttl = 300
    settings.save()
    SearchEngine.objects.get_or_create(
        slug="shop",
        defaults={"name": "Shop Search", "is_active": True, "content_types": ["product"]},
    )


class SearchMembershipGatingTests(TestCase):
    def setUp(self):
        _ensure_search_infra()
        # --reuse-db leaks cache state between runs; start each test clean.
        cache.clear()
        from tests.factories import ProductFactory

        self.gated = ProductFactory(name="Zephyrgate Hidden Item", slug="zephyrgate-hidden")
        self.normal = ProductFactory(name="Zephyrgate Normal Item", slug="zephyrgate-normal")
        ProductMembershipPolicy.objects.create(
            product=self.gated,
            members_only_mode=ProductMembershipPolicy.MODE_VIEW_BLOCKED,
        )
        self.tier = MembershipTier.objects.create(name="Club", slug="club")

    def _member_ctx(self):
        user = User.objects.create_user(username="member1", email="member1@e.com")
        GrantService.convert_customer(user, self.tier)
        ctx = pricing.resolve_access_context(user)
        # Guard the test's premise: the member must actually qualify, otherwise
        # "member sees gated product" would pass for the wrong reason.
        assert ctx.is_member and ctx.tier is not None
        return ctx

    def _search_product_ids(self, ctx):
        results = SearchService().search(QUERY, ctx=ctx)["results"]
        return {r["id"] for r in results if r.get("type") == "product"}

    def _autocomplete_product_ids(self, ctx):
        products = SearchService().autocomplete(QUERY, ctx=ctx)["products"]
        return {p["id"] for p in products}

    def test_view_blocked_product_absent_from_public_search(self):
        ids = self._search_product_ids(pricing.PUBLIC_CONTEXT)
        self.assertIn(self.normal.id, ids)
        self.assertNotIn(self.gated.id, ids)

    def test_member_sees_view_blocked_product_in_search(self):
        ids = self._search_product_ids(self._member_ctx())
        self.assertIn(self.normal.id, ids)
        self.assertIn(self.gated.id, ids)

    def test_view_blocked_product_absent_from_public_autocomplete(self):
        ids = self._autocomplete_product_ids(pricing.PUBLIC_CONTEXT)
        self.assertIn(self.normal.id, ids)
        self.assertNotIn(self.gated.id, ids)

    def test_member_sees_view_blocked_product_in_autocomplete(self):
        ids = self._autocomplete_product_ids(self._member_ctx())
        self.assertIn(self.normal.id, ids)
        self.assertIn(self.gated.id, ids)

    def test_autocomplete_cache_segmented_by_membership(self):
        # Populate the public autocomplete cache first (gated product absent).
        public_ids = self._autocomplete_product_ids(pricing.PUBLIC_CONTEXT)
        self.assertNotIn(self.gated.id, public_ids)

        # A qualifying member must NOT be served the cached public result set:
        # segmented cache keys force a fresh query that includes the gated item.
        member_ids = self._autocomplete_product_ids(self._member_ctx())
        self.assertIn(self.gated.id, member_ids)

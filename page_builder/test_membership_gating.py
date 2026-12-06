"""Membership view-gating in the page-builder element context providers.

Covers the change in ``page_builder/context_providers.py`` where
``product_grid_context``, ``product_list_context`` and ``sale_products_context``
apply ``.visible_to(access_context_for_request(request))`` to their product
querysets. For an anonymous request (resolving to the public context) a
``view_blocked`` product must be dropped from the returned ``products`` list,
while an ordinary published product is kept.

page_builder keeps its tests as top-level ``test_*.py`` modules (no tests/
package), so this mirrors that convention. Site / SiteSettings are seeded here
because visible_to calls ``SiteSettings.get_settings()``.
"""

from decimal import Decimal

from django.contrib.auth.models import AnonymousUser
from django.contrib.sites.models import Site
from django.test import RequestFactory, TestCase

from page_builder.context_providers import (
    product_grid_context,
    product_list_context,
    sale_products_context,
)


def _ensure_core_infra():
    Site.objects.get_or_create(pk=1, defaults={"domain": "testserver", "name": "Test"})
    from core.models import SiteSettings

    if not SiteSettings.objects.filter(pk=1).exists():
        SiteSettings.objects.create(
            pk=1,
            site_name="Test Store",
            admin_email="test@test.spwig.com",
            default_currency="USD",
        )


class ProductProviderMembershipGatingTests(TestCase):
    def setUp(self):
        _ensure_core_infra()
        from membership.models import ProductMembershipPolicy
        from tests.factories import ProductFactory

        # Both products are put on sale so the same pair satisfies the
        # sale_products provider as well as the grid/list providers.
        self.gated = ProductFactory(
            name="PB Hidden Item",
            slug="pb-hidden",
            sale_type="percentage_off",
            sale_value=Decimal("20"),
        )
        self.normal = ProductFactory(
            name="PB Normal Item",
            slug="pb-normal",
            sale_type="percentage_off",
            sale_value=Decimal("20"),
        )
        ProductMembershipPolicy.objects.create(
            product=self.gated,
            members_only_mode=ProductMembershipPolicy.MODE_VIEW_BLOCKED,
        )
        self.rf = RequestFactory()

    def _anon_request(self):
        request = self.rf.get("/")
        request.user = AnonymousUser()
        return request

    @staticmethod
    def _ids(result):
        return {p.id for p in result.get("products", [])}

    def test_product_grid_provider_hides_view_blocked_for_public(self):
        content = {"data_source": "dynamic", "source_type": "all"}
        ids = self._ids(product_grid_context(content, self._anon_request()))
        self.assertIn(self.normal.id, ids)
        self.assertNotIn(self.gated.id, ids)

    def test_product_list_provider_hides_view_blocked_for_public(self):
        content = {"data_source": "dynamic", "source": "recent"}
        ids = self._ids(product_list_context(content, self._anon_request()))
        self.assertIn(self.normal.id, ids)
        self.assertNotIn(self.gated.id, ids)

    def test_sale_products_provider_hides_view_blocked_for_public(self):
        content = {"data_source": "dynamic", "source": "all_sale"}
        ids = self._ids(sale_products_context(content, self._anon_request()))
        self.assertIn(self.normal.id, ids)
        self.assertNotIn(self.gated.id, ids)

    def test_product_grid_provider_hides_view_blocked_when_request_none(self):
        # request=None resolves to PUBLIC_CONTEXT inside access_context_for_request.
        content = {"data_source": "dynamic", "source_type": "all"}
        ids = self._ids(product_grid_context(content, None))
        self.assertIn(self.normal.id, ids)
        self.assertNotIn(self.gated.id, ids)

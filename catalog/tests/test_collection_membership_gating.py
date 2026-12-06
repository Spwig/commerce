"""Membership view-gating on the Collection products API action.

Covers the change in ``catalog/api_views.py`` where
``CollectionViewSet.products`` (the ``/api/catalog/collections/{slug}/products/``
detail action) applies ``.visible_to(access_context_for_request(request))``:
a ``view_blocked`` product in a collection must be absent for an anonymous
caller but present for a qualifying member.
"""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.sites.models import Site
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from catalog.models import Collection
from membership.models import MembershipTier, ProductMembershipPolicy
from membership.services import GrantService

User = get_user_model()


class CollectionProductsMembershipGatingTests(TestCase):
    def setUp(self):
        self.client = APIClient()

        # Site + SiteSettings are required by the currency middleware and by
        # visible_to -> SiteSettings.get_settings(); a blank row fails full_clean.
        if not Site.objects.filter(pk=1).exists():
            Site.objects.create(pk=1, domain="testserver", name="Test Site")
        from core.models import SiteSettings

        SiteSettings.objects.get_or_create(
            pk=1,
            defaults={
                "site_name": "Test Store",
                "admin_email": "admin@test.spwig.com",
                "default_currency": "USD",
            },
        )

        from tests.factories import ProductFactory

        self.gated = ProductFactory(
            name="Collection Hidden Item",
            slug="coll-hidden",
            price=Decimal("30.00"),
            price_currency="USD",
        )
        self.normal = ProductFactory(
            name="Collection Normal Item",
            slug="coll-normal",
            price=Decimal("30.00"),
            price_currency="USD",
        )
        ProductMembershipPolicy.objects.create(
            product=self.gated,
            members_only_mode=ProductMembershipPolicy.MODE_VIEW_BLOCKED,
        )

        self.collection = Collection.objects.create(
            name="Test Collection", slug="test-collection", collection_type="manual"
        )
        self.collection.products.add(self.gated, self.normal)

        self.tier = MembershipTier.objects.create(name="Club", slug="club")

        self.url = reverse("catalog_api:collection-products", kwargs={"slug": self.collection.slug})

    def _member(self):
        user = User.objects.create_user(username="coll_member", email="coll_member@e.com")
        GrantService.convert_customer(user, self.tier)
        return user

    @staticmethod
    def _ids(response):
        data = response.data
        items = data["results"] if isinstance(data, dict) and "results" in data else data
        return {item["id"] for item in items}

    def test_view_blocked_product_excluded_from_collection_products_api(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        ids = self._ids(response)
        self.assertIn(self.normal.id, ids)
        self.assertNotIn(self.gated.id, ids)

    def test_member_sees_view_blocked_product_in_collection_products_api(self):
        self.client.force_authenticate(user=self._member())
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        ids = self._ids(response)
        self.assertIn(self.normal.id, ids)
        self.assertIn(self.gated.id, ids)

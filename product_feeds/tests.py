import types

from django.contrib.sites.models import Site
from django.test import SimpleTestCase, TestCase


class FeedServiceImportSmokeTest(SimpleTestCase):
    """Regression: product_feeds.services.__init__ re-exported ProductFeedItem
    from .formatters which did not export it, causing ImportError at first use
    of any FeedService entry point."""

    def test_feed_service_importable(self):
        from product_feeds.services import (
            BaseFeedFormatter,
            CSVFeedFormatter,
            FeedService,
            JSONFeedFormatter,
            ProductFeedItem,
            XMLFeedFormatter,
        )

        self.assertTrue(callable(FeedService))
        self.assertTrue(callable(BaseFeedFormatter))
        self.assertTrue(callable(XMLFeedFormatter))
        self.assertTrue(callable(CSVFeedFormatter))
        self.assertTrue(callable(JSONFeedFormatter))
        self.assertTrue(callable(ProductFeedItem))


class FeedMembershipGatingTest(TestCase):
    """``FeedService._get_products_queryset`` applies ``.visible_to(PUBLIC_CONTEXT, strict=True)``.

    Feeds are anonymous/public by design, so a ``view_blocked`` product must
    never leak out to an external merchant platform, while an ordinary
    published product stays in the feed.
    """

    def setUp(self):
        Site.objects.get_or_create(pk=1, defaults={"domain": "testserver", "name": "Test"})
        from core.models import SiteSettings

        # visible_to -> SiteSettings.get_settings(); a blank row fails full_clean.
        if not SiteSettings.objects.filter(pk=1).exists():
            SiteSettings.objects.create(
                pk=1,
                site_name="Test Store",
                admin_email="test@test.spwig.com",
                default_currency="USD",
            )

        from membership.models import ProductMembershipPolicy
        from tests.factories import ProductFactory

        self.gated = ProductFactory(name="Feed Hidden Item", slug="feed-hidden")
        self.normal = ProductFactory(name="Feed Normal Item", slug="feed-normal")
        ProductMembershipPolicy.objects.create(
            product=self.gated,
            members_only_mode=ProductMembershipPolicy.MODE_VIEW_BLOCKED,
        )

    def _feed_product_ids(self):
        from product_feeds.services import FeedService

        # _get_products_queryset only touches account.config, so a minimal stub
        # with an empty config is enough to exercise the gating behaviour.
        account = types.SimpleNamespace(config={})
        service = FeedService(account)
        return set(service._get_products_queryset().values_list("id", flat=True))

    def test_view_blocked_product_excluded_from_feed(self):
        ids = self._feed_product_ids()
        self.assertIn(self.normal.id, ids)
        self.assertNotIn(self.gated.id, ids)


class VisibleToStrictModeTest(TestCase):
    """``ProductQuerySet.visible_to(ctx, strict=...)`` fail-direction.

    The feed path passes ``strict=True`` so a resolver error aborts the batch
    instead of silently publishing a hidden SKU. A live-shopper surface uses the
    default (``strict=False``) and fails open. Both directions are asserted under
    the same induced fault so the two behaviours can't be conflated.
    """

    def setUp(self):
        Site.objects.get_or_create(pk=1, defaults={"domain": "testserver", "name": "Test"})
        from core.models import SiteSettings

        if not SiteSettings.objects.filter(pk=1).exists():
            SiteSettings.objects.create(
                pk=1,
                site_name="Test Store",
                admin_email="test@test.spwig.com",
                default_currency="USD",
            )

        from membership.models import ProductMembershipPolicy
        from tests.factories import ProductFactory

        # A view_blocked product: a *working* public visible_to would drop it, so
        # its presence in the strict=False result proves the call failed open.
        self.gated = ProductFactory(name="Strict Hidden Item", slug="strict-hidden")
        ProductMembershipPolicy.objects.create(
            product=self.gated,
            members_only_mode=ProductMembershipPolicy.MODE_VIEW_BLOCKED,
        )

    def test_feed_queryset_strict_raises_on_resolver_error(self):
        from unittest.mock import patch

        from catalog.models import Product
        from core.models import SiteSettings
        from membership.pricing import PUBLIC_CONTEXT

        base = Product.objects.filter(pk=self.gated.pk)

        # Force an internal error inside visible_to (the store-default lookup).
        with patch.object(SiteSettings, "get_settings", side_effect=RuntimeError("boom")):
            # strict=True (the feed's call): the error propagates so the batch aborts.
            with self.assertRaises(RuntimeError):
                list(base.visible_to(PUBLIC_CONTEXT, strict=True))

            # Default (strict=False): fails open — returns the unfiltered queryset,
            # so even the view_blocked product survives rather than the catalog
            # being hidden by a membership bug.
            fail_open_ids = set(base.visible_to(PUBLIC_CONTEXT).values_list("id", flat=True))
            self.assertIn(self.gated.id, fail_open_ids)

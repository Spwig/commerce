"""
Behaviour tests for geoip.services.analytics_service.

Cover the four findings fixed in the referrer/campaign/geographic
aggregations:

* referrer domains are aggregated across *all* matching rows before the
  top-N limit, so a domain spread over many low-count URLs is not
  truncated or undercounted;
* self-referrals (the shop's own domain) are excluded from referrer stats;
* campaign page-view totals count only PageView rows inside the requested
  range, not a visitor's lifetime counter;
* geographic page-view totals count only PageView rows inside the range.
"""

from datetime import timedelta

import pytest
from django.contrib.sites.models import Site
from django.utils import timezone

from geoip.models import PageView, VisitorLocation
from geoip.services.analytics_service import (
    get_campaign_stats,
    get_geographic_distribution,
    get_referrer_stats,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.geoip]


def _make_pageview(*, visitor=None, referrer="", when=None, is_bot=False):
    """Create a PageView and force its auto_now_add timestamp to ``when``."""
    pv = PageView.objects.create(
        visitor=visitor,
        session_key=(visitor.session_key if visitor else "anon"),
        url=referrer or "https://shop.test/",
        url_path="/",
        referrer=referrer,
        is_bot=is_bot,
    )
    if when is not None:
        PageView.objects.filter(pk=pv.pk).update(timestamp=when)
    return pv


@pytest.fixture
def window():
    """A (start, end) range plus a timestamp that falls before it."""
    now = timezone.now()
    start = now - timedelta(days=7)
    end = now
    before = now - timedelta(days=30)
    inside = now - timedelta(days=1)
    return start, end, before, inside


class TestReferrerStats:
    def test_domain_counts_are_aggregated_across_all_urls_before_limiting(self, window):
        """A domain spread over many distinct URLs is summed in full, not
        dropped by an early per-URL top-N cut."""
        start, end, _before, inside = window

        # One domain spread across 25 distinct URLs, one view each (total 25).
        for i in range(25):
            _make_pageview(referrer=f"https://spread.test/article-{i}", when=inside)
        # 20 unrelated domains, each a single URL with 2 views (total 2 each).
        for d in range(20):
            for _ in range(2):
                _make_pageview(referrer=f"https://other{d}.test/", when=inside)

        results = get_referrer_stats(start, end, limit=20)
        by_domain = {r["referrer"]: r["count"] for r in results}

        assert by_domain.get("spread.test") == 25
        # It is the single largest source, so it must rank first.
        assert results[0]["referrer"] == "spread.test"

    def test_self_referrals_are_excluded(self, window):
        """Referrers on the shop's own domain are internal navigation and
        must not appear as external referrers."""
        start, end, _before, inside = window
        site = Site.objects.get(pk=1)
        site.domain = "myshop.test"
        site.save(update_fields=["domain"])

        _make_pageview(referrer="https://myshop.test/collections", when=inside)
        _make_pageview(referrer="https://external.test/post", when=inside)

        domains = {r["referrer"] for r in get_referrer_stats(start, end)}

        assert "external.test" in domains
        assert "myshop.test" not in domains

    def test_www_prefix_is_normalised(self, window):
        """``www.`` and a bare host collapse to the same domain bucket."""
        start, end, _before, inside = window
        _make_pageview(referrer="https://www.news.test/a", when=inside)
        _make_pageview(referrer="https://news.test/b", when=inside)

        by_domain = {r["referrer"]: r["count"] for r in get_referrer_stats(start, end)}

        assert by_domain.get("news.test") == 2


class TestCampaignStats:
    def test_page_views_count_only_in_range_rows(self, window):
        """Campaign page_views reflect PageView rows inside the range, not a
        visitor's lifetime page_views counter."""
        start, end, before, inside = window
        visitor = VisitorLocation.objects.create(
            session_key="utm-visitor",
            ip_address="198.51.100.7",
            utm_source="google",
            utm_medium="cpc",
            utm_campaign="winter",
            page_views=999,  # lifetime counter must be ignored
        )
        _make_pageview(visitor=visitor, when=inside)
        _make_pageview(visitor=visitor, when=inside)
        _make_pageview(visitor=visitor, when=before)  # outside range

        rows = get_campaign_stats(start, end)

        assert len(rows) == 1
        assert rows[0]["utm_source"] == "google"
        assert rows[0]["page_views"] == 2
        assert rows[0]["visitors"] == 1

    def test_bot_traffic_is_excluded(self, window):
        start, end, _before, inside = window
        visitor = VisitorLocation.objects.create(
            session_key="utm-bot",
            ip_address="198.51.100.8",
            utm_source="google",
        )
        _make_pageview(visitor=visitor, when=inside, is_bot=True)

        assert get_campaign_stats(start, end) == []


class TestGeographicDistribution:
    def test_page_views_count_only_in_range_rows(self, window):
        """Geographic page_views reflect in-range PageView rows, not a
        lifetime counter."""
        start, end, before, inside = window
        visitor = VisitorLocation.objects.create(
            session_key="geo-visitor",
            ip_address="198.51.100.9",
            resolved_country="US",
            page_views=999,  # lifetime counter must be ignored
        )
        _make_pageview(visitor=visitor, when=inside)
        _make_pageview(visitor=visitor, when=inside)
        _make_pageview(visitor=visitor, when=inside)
        _make_pageview(visitor=visitor, when=before)  # outside range

        rows = get_geographic_distribution(start, end)

        assert len(rows) == 1
        assert rows[0]["resolved_country"] == "US"
        assert rows[0]["page_views"] == 3
        assert rows[0]["visitors"] == 1

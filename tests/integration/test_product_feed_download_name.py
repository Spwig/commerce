"""A downloaded feed is named after what it holds, so a spreadsheet splits it correctly."""

from datetime import timedelta

import pytest
from django.contrib.sites.models import Site
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from component_updates.models import ComponentRegistry
from product_feeds.models import FeedProviderAccount, ProductFeed
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db


def _download(config):
    site, _ = Site.objects.get_or_create(pk=1, defaults={"domain": "testserver", "name": "T"})
    component = ComponentRegistry.objects.create(
        slug="test-feeds",
        name="Test feeds",
        component_type="product_feed_provider",
        current_version="1.0.0",
    )
    account = FeedProviderAccount.objects.create(
        site=site, component=component, name="Feed", config=config
    )
    ProductFeed.objects.create(
        account=account,
        feed_format="csv",
        content="id\ttitle\n1\tShirt\n",
        expires_at=timezone.now() + timedelta(days=1),
    )
    client = Client()
    client.force_login(UserFactory(staff=True))
    return client.get(reverse("product_feeds:download_feed", args=[account.pk]))


def test_a_tab_separated_feed_downloads_as_a_tsv_file():
    response = _download(config={})

    assert response.status_code == 200
    assert response["Content-Disposition"].endswith('_feed.tsv"')
    assert response["Content-Type"].startswith("text/tab-separated-values")


def test_a_comma_separated_feed_downloads_as_a_csv_file():
    response = _download(config={"format_config": {"csv": {"delimiter": ","}}})

    assert response["Content-Disposition"].endswith('_feed.csv"')
    assert response["Content-Type"].startswith("text/csv")

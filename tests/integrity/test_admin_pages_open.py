"""Every list and every "add" page of the admin opens for the owner of the store."""

import pytest
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse
from djmoney.money import Money

from catalog.models import GiftCard, GiftCardTransaction, LicenseKey
from core.widgets import IconPickerWidget
from design.models import PageTier
from domain_ssl.models import DomainConfiguration
from email_system.models import EmailTemplate
from orders.models import Order
from tests.factories import OrderItemFactory, ProductFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integrity]


@pytest.fixture
def owner(site_settings):
    user = get_user_model().objects.create_superuser("owner", "owner@example.com", "password")
    client = Client()
    client.force_login(user, backend="django.contrib.auth.backends.ModelBackend")
    return client


def test_lists_and_add_pages_open(owner):
    failed, checked = {}, 0
    for model in admin.site._registry:
        for page in ("changelist", "add"):
            if page == "add" and not model._meta.managed:
                continue
            url = reverse(f"admin:{model._meta.app_label}_{model._meta.model_name}_{page}")
            checked += 1
            try:
                status = owner.get(url).status_code
            except Exception as error:
                status = f"{type(error).__name__}: {error}"[:200]
            # Some only lead to a wizard, and some can't be added by hand
            if status not in (200, 301, 302, 403):
                failed[url] = status
    assert not failed, "\n".join(f"{url} {status}" for url, status in failed.items())
    assert checked >= 400  # guards against the loop quietly finding nothing


def test_adding_an_order_asks_first(owner):
    """The button in the list of orders led to a page that did not exist."""
    url = reverse("admin:orders_order_add")
    assert b"csrfmiddlewaretoken" in owner.get(url).content
    assert not Order.objects.exists()
    order_page = owner.post(url)["Location"]
    assert order_page == reverse("admin:orders_order_change", args=[Order.objects.get().pk])
    assert owner.get(order_page).status_code == 200


def test_duplicating_a_newsletter_asks_first(owner):
    newsletter = EmailTemplate.objects.create(
        template_type="newsletter", subject="Hello", language_code="en", site_id=1
    )
    url = reverse("email_system:newsletter_duplicate", args=[newsletter.pk])
    assert b"Hello" in owner.get(url).content
    assert EmailTemplate.objects.filter(template_type="newsletter").count() == 1
    owner.post(url)
    assert EmailTemplate.objects.filter(template_type="newsletter").count() == 2


def test_pages_of_single_records_open(owner):
    """Each of these failed for every record."""
    card = GiftCard.objects.create(
        product=ProductFactory(product_type="gift_card"),
        initial_value=Money(50, "USD"),
        recipient_email="recipient@example.com",
    )
    records = [
        GiftCardTransaction.objects.create(
            gift_card=card,
            transaction_type="issue",
            amount=card.initial_value,
            balance_after=card.initial_value,
        ),
        LicenseKey.objects.create(key="ABCD-EFGH", order_item=OrderItemFactory()),
        PageTier.objects.first() or PageTier.objects.create(page_type="test", tier="C"),
        DomainConfiguration.get_instance(),
    ]
    for record in records:
        meta = record._meta
        url = reverse(f"admin:{meta.app_label}_{meta.model_name}_change", args=[record.pk])
        assert owner.get(url).status_code == 200, url


def test_revoking_a_licence_key_ends_it_on_all_devices(owner):
    """The action failed halfway, and the devices stayed active."""
    key = LicenseKey.objects.create(key="ABCD-EFGH", order_item=OrderItemFactory())
    device = key.activations.create(device_identifier="device-1", device_name="<b>Laptop</b>")
    page = owner.get(reverse("admin:catalog_licensekey_change", args=[key.pk])).content.decode()
    assert "&lt;b&gt;Laptop" in page
    assert "<b>Laptop" not in page

    owner.post(
        reverse("admin:catalog_licensekey_changelist"),
        {"action": "revoke_licenses", "_selected_action": [key.pk]},
    )

    key.refresh_from_db()
    device.refresh_from_db()
    assert (key.status, device.is_active) == ("revoked", False)


def test_icon_with_a_style_is_recognised():
    """In the image, where this is compiled, it ended the whole process."""
    context = IconPickerWidget().get_context("icon", "fas fa-star", {})
    assert "star" in str(context).lower()

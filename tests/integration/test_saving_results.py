"""Results that were worked out and then lost, because saving them failed."""

import base64
import io
from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from PIL import Image

from customizable_product.models import DesignSnapshot, ProductDesignConfig, ProductSurface
from customizable_product.tasks import render_design_snapshot
from media_library.models import MediaAsset
from shipping.models import ProviderAccount
from shipping.providers.registry import ProviderRegistry
from tests.factories import ComponentRegistryFactory, OrderItemFactory, ProductFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


@pytest.fixture
def owner_client(client, site_settings):
    owner = get_user_model().objects.create_superuser("owner", "owner@example.com", "password")
    client.force_login(owner, backend="django.contrib.auth.backends.ModelBackend")
    return client


@pytest.mark.parametrize(
    ("result", "expected"),
    [
        ({"success": True}, ("connected", "")),
        ({"success": False, "message": "Wrong key"}, ("error", "Wrong key")),
        ({"success": False}, ("error", "")),
    ],
)
@pytest.mark.parametrize("where", ["admin", "api"])
def test_result_of_a_shipping_connection_test_is_kept(owner_client, where, result, expected):
    owner = get_user_model().objects.get(username="owner")
    account = ProviderAccount.objects.create(
        user=owner,
        component=ComponentRegistryFactory(component_type="shipping_provider"),
        credentials_encrypted={},
    )
    url = {
        "admin": reverse("shipping:provider_test_connection", args=[account.pk]),
        "api": reverse("shipping_api:provider-test-connection", args=[account.pk]),
    }[where]

    with patch.object(ProviderRegistry, "get_provider") as provider_class:
        provider_class.return_value.return_value.test_connection.return_value = result
        answer = owner_client.post(url)

    assert (answer.status_code, answer.json()) == (200, result)
    account.refresh_from_db()
    assert (account.connection_status, account.connection_error) == expected


@pytest.fixture
def customizable():
    product = ProductFactory(product_type="customizable")
    config = ProductDesignConfig.objects.create(product=product)
    ProductSurface.objects.create(
        design_config=config, name="Front", slug="front", dimension_unit="in", width=1, height=1
    )
    return product


def test_print_files_of_an_ordered_design_are_created(customizable):
    """The merchant had a paid order and nothing to print."""
    text = {"type": "textbox", "text": "Hello", "left": 5, "top": 5, "fontSize": 20}
    snapshot = DesignSnapshot.objects.create(
        order_item=OrderItemFactory(product=customizable),
        design_data={"surfaces": {"front": {"canvas_json": {"objects": [text]}}}},
    )

    render_design_snapshot(snapshot.pk)

    snapshot.refresh_from_db()
    assert snapshot.is_rendered
    print_file = MediaAsset.objects.get(pk=snapshot.fulfillment_files["front"])
    assert print_file.mime_type == "image/png"
    assert print_file.file_size == print_file.original_file.size > 0


def test_missing_print_files_can_be_created_later(owner_client, customizable):
    """For the orders that were placed while it did not work."""
    missing, done = (
        DesignSnapshot.objects.create(
            order_item=OrderItemFactory(product=customizable), is_rendered=is_rendered
        )
        for is_rendered in (False, True)
    )

    with patch.object(render_design_snapshot, "delay") as render:
        owner_client.post(
            reverse("admin:customizable_product_designsnapshot_changelist"),
            {"action": "create_print_files", "_selected_action": [missing.pk, done.pk]},
        )

    render.assert_called_once_with(missing.pk)


def test_thumbnail_of_a_design_is_saved(owner_client, customizable):
    picture = io.BytesIO()
    Image.new("RGB", (4, 4), "red").save(picture, "PNG")
    data = "data:image/png;base64," + base64.b64encode(picture.getvalue()).decode()

    answer = owner_client.post(
        reverse("customizable_product:capture_thumbnail", args=[customizable.pk]),
        {"image_data": data, "target_type": "surface", "target_id": 1},
        content_type="application/json",
    )

    asset = MediaAsset.objects.get(pk=answer.json()["asset_id"])
    assert (asset.mime_type, asset.file_size) == ("image/png", len(picture.getvalue()))

"""What customers write in an address is printed on documents, and nothing else happens with it."""

import base64
import re
from unittest.mock import patch

import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from orders.models import Order
from shipping.models import Shipment
from shipping.services.document_service import DocumentService
from tests.factories import CarrierPresetFactory
from tests.integration.test_payment_retry import (  # noqa: F401  (fixtures)
    ADDRESS,
    Shopper,
    _pay,
    method,
    product,
    providers,
    request_limits,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

PICTURE = '<img src="http://picture.invalid/a.png" width="9" height="9"/>'


@pytest.fixture(autouse=True)
def readable_documents(monkeypatch):
    monkeypatch.setattr("reportlab.rl_config.pageCompression", 0)


@pytest.fixture
def opened():
    """Files and URLs that ReportLab opens for a picture."""
    with patch("reportlab.lib.utils.open_for_read", side_effect=OSError("/secret")) as opened:
        yield opened


@pytest.fixture
def order(providers, product, method, customer_user, django_capture_on_commit_callbacks):  # noqa: F811
    """An order by a customer who wrote markup in each line of the address."""
    shopper = Shopper(django_capture_on_commit_callbacks, customer_user)
    shopper.add(product)
    address = {"name": f"N{PICTURE}", "address1": f"A{PICTURE}", "address2": f"B{PICTURE}"}
    shopper.deliver_to({**ADDRESS, **address, "city": f"C{PICTURE}"}, method)
    _pay(shopper, providers[0][0])
    order = Order.objects.get()
    assert order.shipping_address1 == f"A{PICTURE}"  # the checkout accepts it
    Shipment.objects.create(
        order=order,
        user=order.user,
        carrier_preset=CarrierPresetFactory(),
        origin_country="US",
        dest_country="US",
        packages=[{"weight": 100}],
    )
    return order


def _printed(pdf):
    return "".join(re.findall(r"\((.*?)\) Tj", pdf.decode("latin-1")))


@pytest.mark.parametrize("document", ["order_packing_slip_pdf", "order_invoice_pdf"])
def test_markup_in_an_address_is_only_text_for_staff(order, opened, admin_user, document):
    app = APIClient()
    app.force_authenticate(admin_user)
    answer = app.get(reverse(f"admin_api:{document}", args=[order.order_number]))
    assert answer.status_code == 200, answer.content
    assert "picture.invalid" in _printed(answer.content)
    opened.assert_not_called()


@pytest.mark.parametrize("document", ["packing-slip", "commercial-invoice"])
def test_markup_in_an_address_is_only_text_for_the_customer(order, opened, document):
    answer = _get(order, document)
    assert answer.status_code == 200, answer.content
    pdf = base64.b64decode(answer.json()["document_url"].partition(",")[2])
    assert "picture.invalid" in _printed(pdf)
    opened.assert_not_called()


def _get(order, document):
    customer = APIClient()
    customer.force_authenticate(order.user)
    return customer.get(f"/api/orders/{order.order_number}/documents/{document}/")


@pytest.mark.parametrize("document", ["packing-slip", "commercial-invoice"])
def test_customers_are_not_told_why_a_document_failed(order, document):
    generate = f"generate_{document.replace('-', '_')}"
    with patch.object(DocumentService, generate, side_effect=OSError("/secret")):
        answer = _get(order, document)
    assert answer.status_code == 500
    assert "secret" not in answer.content.decode()

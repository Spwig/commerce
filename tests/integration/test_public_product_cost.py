"""What a merchant paid for a product is never shown to visitors."""

from decimal import Decimal

import pytest
from djmoney.money import Money

from tests.factories import UserFactory

pytestmark = pytest.mark.django_db

COST = "13.37"


@pytest.fixture
def product_with_cost(simple_product):
    simple_product.cost = Money(Decimal(COST), "USD")
    simple_product.save()
    return simple_product


@pytest.mark.parametrize("signed_in", [False, True])
@pytest.mark.parametrize("path", ["/api/catalog/products/{slug}/", "/api/catalog/products/"])
def test_product_api_never_returns_the_cost(client, product_with_cost, path, signed_in):
    if signed_in:
        client.force_login(UserFactory(), backend="django.contrib.auth.backends.ModelBackend")
    response = client.get(path.format(slug=product_with_cost.slug))
    assert response.status_code == 200
    body = response.content.decode()
    assert product_with_cost.name in body
    assert "cost_amount" not in body
    assert COST not in body


def test_product_page_never_shows_the_cost(client, product_with_cost):
    response = client.get(product_with_cost.get_absolute_url(), follow=True)
    assert response.status_code == 200
    body = response.content.decode()
    assert product_with_cost.name in body
    assert COST not in body

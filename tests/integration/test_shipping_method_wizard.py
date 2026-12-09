"""The shipping method wizard saves what the merchant entered, or says what is wrong."""

from decimal import Decimal
from unittest import mock

import pytest
from django.urls import reverse

from cart.models import ShippingMethod
from tests.factories import LocationFactory, ShippingZoneFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


@pytest.fixture
def staff(client, admin_user, site_settings):
    client.force_login(admin_user, backend="django.contrib.auth.backends.ModelBackend")
    return client


def _step(staff, number, data=None, ok=True):
    response = staff.post(reverse(f"cart:method_wizard_step{number}"), data or {})
    assert response.status_code == (302 if ok else 200), response.content[:500]
    return response


def _basics(staff, **data):
    _step(staff, 1, {"name": "Courier", "is_active": "on", "method_type": "flat_rate"} | data)


def test_wizard_creates_a_flat_rate_method(staff):
    zone = ShippingZoneFactory()
    _basics(staff, flat_rate_cost="7.50")
    for number in (2, 3, 4, 5):
        assert staff.get(reverse(f"cart:method_wizard_step{number}")).status_code == 200
        _step(
            staff,
            number,
            {
                3: {"zones": [zone.pk]},
                4: {"min_delivery_days": "2", "max_delivery_days": "4", "sort_order": "3"},
            }.get(number),
        )
    method = ShippingMethod.objects.get()
    assert method.flat_rate_cost.amount == Decimal("7.50")
    assert (method.min_delivery_days, method.max_delivery_days, method.sort_order) == (2, 4, 3)
    assert list(method.zones.all()) == [zone]


def test_going_back_to_make_shipping_free_is_kept(staff):
    _basics(staff, flat_rate_cost="7.50")
    _basics(staff, flat_rate_cost="0")
    _step(staff, 4)
    _step(staff, 5)
    assert ShippingMethod.objects.get().flat_rate_cost.amount == 0


@pytest.mark.parametrize(
    "data",
    [
        {"min_delivery_days": "soon"},
        {"min_delivery_days": "-1"},
        {"min_delivery_days": "9", "max_delivery_days": "2"},
        {"max_delivery_days": "3000000"},
        {"sort_order": "first"},
    ],
)
def test_wrong_delivery_times_are_refused_with_a_message(staff, data):
    _basics(staff, flat_rate_cost="7.50")
    response = _step(staff, 4, data, ok=False)
    assert [str(m) for m in response.context["messages"]]
    assert "min_delivery_days" not in staff.session["method_wizard_data"]


def test_a_mistake_does_not_lose_the_other_entries(staff):
    _basics(staff, flat_rate_cost="7.50")
    entered = {"min_delivery_days": "17", "max_delivery_days": "13", "sort_order": "42"}
    page = _step(staff, 4, entered, ok=False).content.decode()
    for value in entered.values():
        assert f'value="{value}"' in page


def test_only_open_pickup_locations_are_offered_and_kept(staff):
    open_, closed, no_pickup = (
        LocationFactory(accepts_pickup=True),
        LocationFactory(accepts_pickup=True, is_active=False),
        LocationFactory(accepts_pickup=False),
    )
    _basics(staff, method_type="local_pickup")
    page = staff.get(reverse("cart:method_wizard_step4")).content.decode()
    assert open_.name in page
    assert closed.name not in page and no_pickup.name not in page

    _step(staff, 4, {"pickup_locations": [open_.pk, closed.pk, no_pickup.pk, "nonsense"]})
    _step(staff, 5)
    assert list(ShippingMethod.objects.get().pickup_locations.all()) == [open_]


def test_a_failure_while_saving_leaves_no_half_finished_method(staff):
    _basics(staff, flat_rate_cost="7.50")
    _step(staff, 3, {"zones": [ShippingZoneFactory().pk]})
    _step(staff, 4)
    manager = type(ShippingMethod(pk=1).zones)
    with mock.patch.object(manager, "set", side_effect=RuntimeError("database went away")):
        _step(staff, 5)
    assert not ShippingMethod.objects.exists()
    assert "method_wizard_data" in staff.session  # nothing to enter again


def test_sending_the_review_page_twice_creates_one_method(staff):
    _basics(staff, flat_rate_cost="7.50")
    _step(staff, 4)
    _step(staff, 5)
    _step(staff, 5)
    assert ShippingMethod.objects.get().name == "Courier"


def test_a_zone_deleted_meanwhile_does_not_make_the_method_worldwide(staff):
    zone = ShippingZoneFactory()
    _basics(staff, flat_rate_cost="7.50")
    _step(staff, 3, {"zones": [zone.pk]})
    _step(staff, 4)
    zone.delete()
    assert _step(staff, 5).url == reverse("cart:method_wizard_step3")
    assert not ShippingMethod.objects.exists()

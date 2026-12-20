"""What a customer can see and do with their return requests through the API.

* The merchant's internal notes (merchant_notes) never reach the customer.
* A return can't be changed or deleted once made: the merchant works from what
  was asked for, and the reason becomes the refund reason.
* A customer may withdraw their own return while it is still pending.

The merchant's side, in the admin, is unchanged: staff still read and act on the
notes and can cancel at any stage.
"""

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from orders.models import ReturnRequest
from tests.factories import OrderFactory, OrderItemFactory, ReturnRequestFactory, UserFactory

pytestmark = [pytest.mark.django_db]

RETURNS = "/api/return-requests/"
MODEL_BACKEND = "django.contrib.auth.backends.ModelBackend"
INTERNAL_NOTE = "Serial returner - inspect very carefully before refunding."


@pytest.fixture(autouse=True)
def _core_infra(site_settings, django_site):
    """Currency and GeoIP middleware read SiteSettings on every request."""
    return site_settings


def _customer_client(user):
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def _return_for(user, **fields):
    order = OrderFactory(user=user, paid_order=True, delivered=True)
    fields.setdefault("merchant_notes", INTERNAL_NOTE)
    return ReturnRequestFactory(order=order, user=user, **fields)


def _cancel_url(return_request):
    return f"{RETURNS}{return_request.pk}/cancel/"


# ---------------------------------------------------------------------------
# merchant_notes stay with the merchant
# ---------------------------------------------------------------------------


class TestCustomerNeverSeesMerchantNotes:
    def test_return_detail_has_no_merchant_notes(self):
        user = UserFactory()
        return_request = _return_for(user, status="approved")

        answer = _customer_client(user).get(f"{RETURNS}{return_request.pk}/")

        assert answer.status_code == 200
        assert answer.json()["id"] == return_request.pk
        assert "merchant_notes" not in answer.json()
        assert INTERNAL_NOTE not in answer.content.decode()

    def test_return_list_has_no_merchant_notes(self):
        user = UserFactory()
        return_request = _return_for(user)

        answer = _customer_client(user).get(RETURNS)

        assert answer.status_code == 200
        rows = answer.json()["results"]
        assert [row["id"] for row in rows] == [return_request.pk]
        assert "merchant_notes" not in rows[0]
        assert INTERNAL_NOTE not in answer.content.decode()

    def test_cancel_response_has_no_merchant_notes(self):
        user = UserFactory()
        return_request = _return_for(user, status="pending")

        answer = _customer_client(user).post(_cancel_url(return_request))

        assert answer.status_code == 200
        assert "merchant_notes" not in answer.json()["return_request"]
        assert INTERNAL_NOTE not in answer.content.decode()

    def test_new_return_response_has_no_merchant_notes(self, monkeypatch):
        monkeypatch.setattr(
            "email_system.services.email_sender.EmailSendingService.send_template_email",
            lambda *args, **kwargs: None,
        )
        user = UserFactory()
        order = OrderFactory(user=user, paid_order=True, delivered=True)
        item = OrderItemFactory(order=order, quantity=1)

        answer = _customer_client(user).post(
            f"{RETURNS}create-for-order/{order.order_number}/",
            {
                "reason": "defective",
                "items": [{"order_item_id": item.pk, "quantity": 1, "reason": "defective"}],
            },
            format="json",
        )

        assert answer.status_code == 201
        assert "merchant_notes" not in answer.json()["return_request"]


# ---------------------------------------------------------------------------
# No changes or deletion once made
# ---------------------------------------------------------------------------


class TestCustomerCannotChangeOrDeleteAReturn:
    @pytest.mark.parametrize("method", ["put", "patch"])
    def test_changing_a_return_is_not_allowed(self, method):
        user = UserFactory()
        return_request = _return_for(user, status="pending", reason="defective")

        answer = getattr(_customer_client(user), method)(
            f"{RETURNS}{return_request.pk}/",
            {
                "reason": "changed_mind",
                "customer_notes": "Different story now",
                "status": "approved",
            },
            format="json",
        )

        assert answer.status_code == 405
        return_request.refresh_from_db()
        assert return_request.reason == "defective"
        assert return_request.customer_notes == "Product arrived damaged"
        assert return_request.status == "pending"

    def test_deleting_a_return_is_not_allowed(self):
        user = UserFactory()
        return_request = _return_for(user, status="approved")

        answer = _customer_client(user).delete(f"{RETURNS}{return_request.pk}/")

        assert answer.status_code == 405
        assert ReturnRequest.objects.filter(pk=return_request.pk, status="approved").exists()

    def test_posting_to_the_list_does_not_create_a_return(self):
        user = UserFactory()
        order = OrderFactory(user=user, paid_order=True, delivered=True)

        answer = _customer_client(user).post(
            RETURNS, {"order": order.pk, "reason": "defective"}, format="json"
        )

        assert answer.status_code == 405
        assert not ReturnRequest.objects.filter(order=order).exists()


# ---------------------------------------------------------------------------
# Withdrawing a pending return
# ---------------------------------------------------------------------------


class TestCustomerWithdrawsAPendingReturn:
    def test_customer_withdraws_their_own_pending_return(self):
        user = UserFactory()
        return_request = _return_for(user, status="pending")

        answer = _customer_client(user).post(_cancel_url(return_request))

        assert answer.status_code == 200
        assert answer.json()["success"] is True
        assert answer.json()["return_request"]["status"] == "cancelled"
        return_request.refresh_from_db()
        assert return_request.status == "cancelled"

    @pytest.mark.parametrize(
        "status",
        [
            "approved",
            "rejected",
            "label_sent",
            "in_transit",
            "received",
            "inspected",
            "completed",
            "cancelled",
        ],
    )
    def test_a_return_that_is_no_longer_pending_cannot_be_withdrawn(self, status):
        user = UserFactory()
        return_request = _return_for(user, status=status)

        answer = _customer_client(user).post(_cancel_url(return_request))

        assert answer.status_code == 400
        assert answer.json()["success"] is False
        return_request.refresh_from_db()
        assert return_request.status == status

    def test_another_customers_return_is_not_found(self):
        owner = UserFactory()
        return_request = _return_for(owner, status="pending")

        answer = _customer_client(UserFactory()).post(_cancel_url(return_request))

        assert answer.status_code == 404
        return_request.refresh_from_db()
        assert return_request.status == "pending"

    def test_a_visitor_must_sign_in(self):
        return_request = _return_for(UserFactory(), status="pending")

        answer = APIClient().post(_cancel_url(return_request))

        assert answer.status_code == 401
        return_request.refresh_from_db()
        assert return_request.status == "pending"

    def test_withdrawing_is_a_post_only(self):
        user = UserFactory()
        return_request = _return_for(user, status="pending")

        answer = _customer_client(user).get(_cancel_url(return_request))

        assert answer.status_code == 405
        return_request.refresh_from_db()
        assert return_request.status == "pending"


# ---------------------------------------------------------------------------
# The merchant's side is unchanged
# ---------------------------------------------------------------------------


@pytest.fixture
def owner_client(db):
    from django.test import Client

    owner = get_user_model().objects.create_superuser(
        "returns-owner", "returns-owner@staff.test.invalid", "not-a-real-password"
    )
    client = Client()
    client.force_login(owner, backend=MODEL_BACKEND)
    return client


class TestStaffStillWorkWithReturns:
    def test_staff_read_merchant_notes_on_the_admin_return_page(self, owner_client):
        return_request = _return_for(UserFactory(), status="approved")

        answer = owner_client.get(f"/en/admin/orders/returnrequest/{return_request.pk}/change/")

        assert answer.status_code == 200
        assert INTERNAL_NOTE in answer.content.decode()

    def test_staff_can_cancel_a_return_past_pending(self, owner_client):
        return_request = _return_for(UserFactory(), status="approved")

        answer = owner_client.post(
            "/en/admin/orders/returnrequest/",
            {"action": "cancel_returns", "_selected_action": [return_request.pk]},
        )

        assert answer.status_code in (200, 302)
        return_request.refresh_from_db()
        assert return_request.status == "cancelled"

    def test_staff_can_approve_a_pending_return(self, owner_client):
        return_request = _return_for(UserFactory(), status="pending")

        answer = owner_client.post(
            "/en/admin/orders/returnrequest/",
            {"action": "approve_returns", "_selected_action": [return_request.pk]},
        )

        assert answer.status_code in (200, 302)
        return_request.refresh_from_db()
        assert return_request.status == "approved"
        assert return_request.merchant_notes == INTERNAL_NOTE

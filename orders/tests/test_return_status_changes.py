"""Return request status changes can't overwrite a newer status.

A real case: the admin's "Approve selected" loaded a pending return, the
customer then withdrew it, and the approval overwrote "cancelled" and emailed
the customer. Every status change now re-reads the status under a lock and
refuses one that no longer applies. Pinned here:

* every change refuses a stale transition with ReturnStatusConflict, and no
  email goes out;
* the admin bulk actions skip returns that changed after the list was loaded,
  and say which;
* the change form refuses a save when the status moved on since the page was
  opened, and sends a status picked there through the model (checks,
  timestamps, staff attribution, emails);
* cancellations record who and when;
* non-numeric ids are a 404 on the customer API.
"""

from unittest.mock import patch

import pytest
from bs4 import BeautifulSoup
from django.contrib.auth import get_user_model
from django.contrib.messages import get_messages
from django.test import Client
from rest_framework.test import APIClient

from orders.models import ReturnRequest, ReturnStatusConflict
from tests.factories import OrderFactory, ReturnRequestFactory, UserFactory

pytestmark = [pytest.mark.django_db]

MODEL_BACKEND = "django.contrib.auth.backends.ModelBackend"
RETURNS = "/api/return-requests/"
ADMIN_RETURNS = "/en/admin/orders/returnrequest/"
SEND_EMAIL = "email_system.services.email_sender.EmailSendingService.send_template_email"


@pytest.fixture(autouse=True)
def _core_infra(site_settings, django_site):
    return site_settings


@pytest.fixture
def owner(db):
    return get_user_model().objects.create_superuser(
        "returns-status-owner", "returns-status-owner@staff.test.invalid", "not-a-real-password"
    )


@pytest.fixture
def owner_client(owner):
    client = Client()
    client.force_login(owner, backend=MODEL_BACKEND)
    return client


def _return(status="pending", **fields):
    # "other" is a valid reason choice, so a browser-style form POST validates.
    fields.setdefault("reason", "other")
    customer = UserFactory()
    order = OrderFactory(user=customer, paid_order=True, delivered=True)
    return ReturnRequestFactory(order=order, user=customer, status=status, **fields)


def _status(return_request):
    return ReturnRequest.objects.values_list("status", flat=True).get(pk=return_request.pk)


# ---------------------------------------------------------------------------
# Every change refuses a stale transition
# ---------------------------------------------------------------------------

STALE_CHANGES = [
    # (change, status when loaded, status it has by the time the change runs)
    (lambda rr, staff: rr.approve(user=staff), "pending", "cancelled"),
    (lambda rr, staff: rr.reject("Outside the return window", user=staff), "pending", "cancelled"),
    (lambda rr, staff: rr.mark_label_sent(), "approved", "cancelled"),
    (lambda rr, staff: rr.mark_in_transit(tracking_number="TRK1"), "label_sent", "cancelled"),
    (lambda rr, staff: rr.mark_received(user=staff), "in_transit", "cancelled"),
    (lambda rr, staff: rr.mark_inspected("good", user=staff), "received", "cancelled"),
    (lambda rr, staff: rr.complete(), "inspected", "cancelled"),
    (lambda rr, staff: rr.cancel(user=staff), "received", "completed"),
    (lambda rr, staff: rr.cancel_by_customer(), "pending", "approved"),
]
STALE_IDS = [
    "approve",
    "reject",
    "mark_label_sent",
    "mark_in_transit",
    "mark_received",
    "mark_inspected",
    "complete",
    "staff_cancel",
    "customer_cancel",
]


class TestStaleStatusChangesAreRefused:
    @pytest.mark.parametrize(("change", "loaded", "now"), STALE_CHANGES, ids=STALE_IDS)
    def test_a_change_from_a_stale_copy_is_refused_and_sends_no_email(
        self, owner, django_capture_on_commit_callbacks, change, loaded, now
    ):
        stale = _return(status=loaded)
        ReturnRequest.objects.filter(pk=stale.pk).update(status=now)

        with (
            patch(SEND_EMAIL) as send_email,
            django_capture_on_commit_callbacks(execute=True) as callbacks,
        ):
            with pytest.raises(ReturnStatusConflict):
                change(stale, owner)

        assert _status(stale) == now
        assert stale.status == now  # the caller's copy now shows the real status
        assert callbacks == []
        send_email.assert_not_called()

    def test_a_change_that_still_applies_goes_through(self, owner):
        return_request = _return(status="pending")

        return_request.approve(user=owner)

        return_request.refresh_from_db()
        assert return_request.status == "approved"
        assert return_request.approved_by_id == owner.pk
        assert return_request.approved_at is not None

    def test_a_change_does_not_write_back_other_fields_from_a_stale_copy(self, owner):
        stale = _return(status="pending", merchant_notes="")
        ReturnRequest.objects.filter(pk=stale.pk).update(merchant_notes="Photos checked")

        stale.approve(user=owner)

        stale.refresh_from_db()
        assert stale.status == "approved"
        assert stale.merchant_notes == "Photos checked"


# ---------------------------------------------------------------------------
# Admin bulk actions
# ---------------------------------------------------------------------------

BULK_ACTIONS = [
    # (action, model method it calls, status listed, status it moved to meanwhile, result)
    ("approve_returns", "approve", "pending", "cancelled", "approved"),
    ("mark_label_sent", "mark_label_sent", "approved", "cancelled", "label_sent"),
    ("mark_received", "mark_received", "label_sent", "cancelled", "received"),
    ("cancel_returns", "cancel", "inspected", "completed", "cancelled"),
]


class TestAdminBulkActionsSkipChangedReturns:
    @pytest.mark.parametrize(
        ("action", "method", "listed", "meanwhile", "result"),
        BULK_ACTIONS,
        ids=[row[0] for row in BULK_ACTIONS],
    )
    def test_a_return_that_changed_after_the_list_loaded_is_skipped_and_named(
        self, owner_client, monkeypatch, action, method, listed, meanwhile, result
    ):
        moved_on = _return(status=listed)
        untouched = _return(status=listed)
        real_change = getattr(ReturnRequest, method)

        def change_after_it_moved_on(self, *args, **kwargs):
            # The action has already loaded the row; this is the customer (or another
            # staff member) getting in first.
            if self.pk == moved_on.pk:
                ReturnRequest.objects.filter(pk=self.pk).update(status=meanwhile)
            return real_change(self, *args, **kwargs)

        monkeypatch.setattr(ReturnRequest, method, change_after_it_moved_on)

        with patch(SEND_EMAIL):
            answer = owner_client.post(
                ADMIN_RETURNS,
                {"action": action, "_selected_action": [moved_on.pk, untouched.pk]},
            )

        assert answer.status_code in (200, 302)
        assert _status(moved_on) == meanwhile
        assert _status(untouched) == result
        notices = [str(message) for message in get_messages(answer.wsgi_request)]
        label = dict(ReturnRequest.STATUS_CHOICES)[meanwhile]
        skipped = [notice for notice in notices if "skipped" in notice]
        assert len(skipped) == 1, notices
        assert f"#{moved_on.pk} ({label})" in skipped[0]
        assert f"#{untouched.pk}" not in skipped[0]


# ---------------------------------------------------------------------------
# The change form
# ---------------------------------------------------------------------------


def _harvest(html):
    """What a browser would post from the return request change form."""
    form = BeautifulSoup(html, "html.parser").find("form", id="returnrequest_form")
    assert form is not None, "change form not rendered"
    data = {}
    for field in form.find_all("input"):
        name, kind = field.get("name"), (field.get("type") or "text").lower()
        if not name or kind in ("submit", "button", "file"):
            continue
        if kind in ("checkbox", "radio"):
            if field.has_attr("checked"):
                data.setdefault(name, []).append(field.get("value", "on"))
            continue
        data[name] = field.get("value", "")
    for select in form.find_all("select"):
        options = select.find_all("option")
        chosen = [o for o in options if o.has_attr("selected")] or options[:1]
        if select.get("name") and chosen:
            data[select["name"]] = chosen[0].get("value", "")
    for area in form.find_all("textarea"):
        if area.get("name"):
            data[area["name"]] = area.text or ""
    return data


def _open_change_form(client, return_request):
    answer = client.get(f"{ADMIN_RETURNS}{return_request.pk}/change/")
    assert answer.status_code == 200
    data = _harvest(answer.content.decode())
    data["_save"] = "Save"
    return data


def _save(client, return_request, data):
    return client.post(f"{ADMIN_RETURNS}{return_request.pk}/change/", data)


class TestChangeForm:
    def test_the_page_carries_the_status_it_was_opened_with(self, owner_client):
        return_request = _return(status="approved")

        data = _open_change_form(owner_client, return_request)

        assert data["loaded_status"] == "approved"

    def test_saving_a_note_when_nothing_changed_keeps_the_status(self, owner_client):
        return_request = _return(status="pending")
        data = _open_change_form(owner_client, return_request)
        data["merchant_notes"] = "Photos look fine."

        answer = _save(owner_client, return_request, data)

        assert answer.status_code == 302
        return_request.refresh_from_db()
        assert return_request.merchant_notes == "Photos look fine."
        assert return_request.status == "pending"

    def test_saving_after_the_customer_withdrew_is_refused_and_names_the_status(self, owner_client):
        return_request = _return(status="pending")
        data = _open_change_form(owner_client, return_request)
        ReturnRequest.objects.get(pk=return_request.pk).cancel_by_customer()
        data["merchant_notes"] = "Photos look fine."

        answer = _save(owner_client, return_request, data)

        assert answer.status_code == 200
        assert "This return request is now Cancelled" in answer.content.decode()
        return_request.refresh_from_db()
        assert return_request.status == "cancelled"
        assert return_request.merchant_notes == ""

    def test_approving_on_the_form_goes_through_the_model(
        self, owner, owner_client, django_capture_on_commit_callbacks
    ):
        return_request = _return(status="pending")
        data = _open_change_form(owner_client, return_request)
        data["status"] = "approved"

        with (
            patch("orders.emails.send_return_approved_notification") as notify,
            django_capture_on_commit_callbacks(execute=True),
        ):
            answer = _save(owner_client, return_request, data)

        assert answer.status_code == 302
        return_request.refresh_from_db()
        assert return_request.status == "approved"
        assert return_request.approved_by_id == owner.pk
        assert return_request.approved_at is not None
        notify.assert_called_once()
        assert notify.call_args.args[0].pk == return_request.pk

    def test_rejecting_without_a_reason_is_refused(self, owner_client):
        return_request = _return(status="pending", rejection_reason="")
        data = _open_change_form(owner_client, return_request)
        data["status"] = "rejected"
        data["rejection_reason"] = ""

        answer = _save(owner_client, return_request, data)

        assert answer.status_code == 200
        assert "Give the customer a reason when rejecting a return." in answer.content.decode()
        assert _status(return_request) == "pending"

    def test_rejecting_with_a_reason_goes_through_the_model(
        self, owner, owner_client, django_capture_on_commit_callbacks
    ):
        return_request = _return(status="pending", rejection_reason="")
        data = _open_change_form(owner_client, return_request)
        data["status"] = "rejected"
        data["rejection_reason"] = "Bought more than 60 days ago."

        with (
            patch("orders.emails.send_return_rejected_notification") as notify,
            django_capture_on_commit_callbacks(execute=True),
        ):
            answer = _save(owner_client, return_request, data)

        assert answer.status_code == 302
        return_request.refresh_from_db()
        assert return_request.status == "rejected"
        assert return_request.rejection_reason == "Bought more than 60 days ago."
        assert return_request.rejected_at is not None
        notify.assert_called_once()

    def test_pending_straight_to_completed_is_refused(self, owner_client):
        return_request = _return(status="pending")
        data = _open_change_form(owner_client, return_request)
        data["status"] = "completed"

        answer = _save(owner_client, return_request, data)

        assert answer.status_code == 200
        assert "Pending Approval to Completed" in answer.content.decode()
        return_request.refresh_from_db()
        assert return_request.status == "pending"
        assert return_request.completed_at is None


# ---------------------------------------------------------------------------
# Who cancelled, and when
# ---------------------------------------------------------------------------


class TestCancellationsRecordWhoAndWhen:
    def test_a_customer_withdrawal_records_the_customer(self):
        return_request = _return(status="pending")
        client = APIClient()
        client.force_authenticate(user=return_request.user)

        answer = client.post(f"{RETURNS}{return_request.pk}/cancel/")

        assert answer.status_code == 200
        assert answer.json()["return_request"]["cancelled_at"]
        return_request.refresh_from_db()
        assert return_request.cancelled_by_id == return_request.user_id
        assert return_request.cancelled_at is not None

    def test_an_admin_cancel_records_the_staff_member(self, owner, owner_client):
        return_request = _return(status="approved")

        owner_client.post(
            ADMIN_RETURNS, {"action": "cancel_returns", "_selected_action": [return_request.pk]}
        )

        return_request.refresh_from_db()
        assert return_request.status == "cancelled"
        assert return_request.cancelled_by_id == owner.pk
        assert return_request.cancelled_at is not None


# ---------------------------------------------------------------------------
# Ids on the customer API
# ---------------------------------------------------------------------------


class TestNonNumericIdsAreNotFound:
    @pytest.mark.parametrize(
        ("method", "path"),
        [
            ("get", "abc/"),
            ("get", "12abc/"),
            ("post", "abc/cancel/"),
            ("get", "abc/return-label/"),
        ],
        ids=["detail", "detail-mixed", "cancel", "return-label"],
    )
    def test_a_non_numeric_id_is_a_404(self, method, path):
        client = APIClient()
        client.force_authenticate(user=UserFactory())

        answer = getattr(client, method)(f"{RETURNS}{path}")

        assert answer.status_code == 404

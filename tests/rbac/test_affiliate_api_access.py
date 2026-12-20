"""
Who may write what through ``/api/affiliate/``.

An affiliate is an ordinary customer account with an affiliate profile. Affiliates
look after their own contact details and links and ask for payouts. The programs and
their commission rates, approvals, and the amount and status of a payout belong to
the merchant, that is, to staff with the "marketing" category.

Every refusal has a counterpart that goes through, either as a second field in the same
request or as the same request from an authorised caller.
"""

from decimal import Decimal

import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from affiliate.models import (
    Affiliate,
    AffiliateProgramMembership,
    Commission,
    Link,
    Payout,
    Program,
)
from tests.factories import OrderFactory, UserFactory
from tests.rbac.conftest import MODEL_BACKEND

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integrity,
    pytest.mark.usefixtures("no_background_work"),
]


def _client(user=None):
    client = APIClient()
    if user is not None:
        client.force_login(user, backend=MODEL_BACKEND)
    return client


def _url(basename, obj=None):
    if obj is None:
        return reverse(f"affiliate_api:{basename}-list")
    return reverse(f"affiliate_api:{basename}-detail", args=[obj.pk])


def _make_affiliate(username):
    return Affiliate.objects.create(
        user=UserFactory(username=username),
        payment_email=f"{username}@customer.test.invalid",
        status="active",
    )


@pytest.fixture
def program(owner):
    """Its links may lead to shop.example.com, a partner site of the store."""
    return Program.objects.create(
        name="Gates program",
        slug="gates-program",
        merchant=owner,
        commission_value=Decimal("5.00"),
        allowed_destination_hosts="shop.example.com",
    )


@pytest.fixture
def affiliate(program):
    """Approved for ``program``, with 80.00 of approved commission to pay out.

    In two commissions, as a payout is for whole commissions: 60.00 and 20.00.
    """
    affiliate = _make_affiliate("affiliate")
    AffiliateProgramMembership.objects.create(
        affiliate=affiliate, program=program, status="approved"
    )
    for amount in ("60.00", "20.00"):
        Commission.objects.create(
            affiliate=affiliate,
            program=program,
            order=OrderFactory(),
            amount=Decimal(amount),
            status="approved",
        )
    return affiliate


@pytest.fixture
def other_affiliate(db):
    return _make_affiliate("second")


@pytest.fixture
def marketing_manager(staff_with_role):
    return staff_with_role("marketing-manager", {"marketing": "full"})


@pytest.fixture
def marketing_viewer(staff_with_role):
    return staff_with_role("marketing-viewer", {"marketing": "view"})


# ---------------------------------------------------------------------------
# Programs
# ---------------------------------------------------------------------------


def _program_data(merchant):
    return {
        "name": "New program",
        "merchant": merchant.pk,
        "commission_value": "90.00",
        "auto_approve_affiliates": True,
    }


@pytest.mark.parametrize("who", ["affiliate", "content_staff", "marketing_viewer"])
def test_programs_can_only_be_written_with_full_marketing_access(request, program, who):
    caller = request.getfixturevalue(who)
    user = getattr(caller, "user", caller)
    client = _client(user)

    responses = [
        client.post(_url("program"), _program_data(user), format="json"),
        client.patch(_url("program", program), {"commission_value": "90.00"}, format="json"),
        client.put(_url("program", program), _program_data(user), format="json"),
        client.delete(_url("program", program)),
    ]

    assert [r.status_code for r in responses] == [403, 403, 403, 403]
    assert list(Program.objects.values_list("pk", "commission_value")) == [
        (program.pk, Decimal("5.00"))
    ]


def test_being_named_as_the_merchant_of_a_program_does_not_allow_a_customer_to_edit_it(program):
    customer = UserFactory(username="customer")
    Program.objects.filter(pk=program.pk).update(merchant=customer)

    response = _client(customer).patch(
        _url("program", program), {"commission_value": "90.00"}, format="json"
    )

    program.refresh_from_db()
    assert program.commission_value == Decimal("5.00")
    assert response.status_code == 403


def test_marketing_full_role_can_create_edit_and_delete_a_program(marketing_manager, program):
    client = _client(marketing_manager)

    created = client.post(_url("program"), _program_data(marketing_manager), format="json")
    edited = client.patch(_url("program", program), {"commission_value": "7.50"}, format="json")

    assert [created.status_code, edited.status_code] == [201, 200]
    assert Program.objects.get(name="New program").commission_value == Decimal("90.00")
    program.refresh_from_db()
    assert program.commission_value == Decimal("7.50")

    assert client.delete(_url("program", program)).status_code == 204
    assert not Program.objects.filter(pk=program.pk).exists()


def test_programs_created_through_the_api_each_get_their_own_slug(marketing_manager):
    client = _client(marketing_manager)

    created = [
        client.post(_url("program"), _program_data(marketing_manager), format="json")
        for _ in range(2)
    ]

    assert [response.status_code for response in created] == [201, 201]
    assert [response.json()["slug"] for response in created] == ["new-program", "new-program-2"]


def test_everyone_can_read_active_programs_and_only_marketing_staff_the_others(
    owner, program, affiliate, content_staff, marketing_viewer
):
    Program.objects.create(
        name="Paused", slug="paused", merchant=owner, commission_value=5, status="paused"
    )

    def names(user=None):
        response = _client(user).get(_url("program"))
        assert response.status_code == 200
        return {row["name"] for row in response.json()["results"]}

    assert names() == {"Gates program"}
    assert names(affiliate.user) == {"Gates program"}
    assert names(content_staff) == {"Gates program"}
    assert names(marketing_viewer) == {"Gates program", "Paused"}


def test_affiliate_can_apply_to_a_program_and_waits_for_approval(program, other_affiliate):
    url = reverse("affiliate_api:program-apply", args=[program.pk])

    response = _client(other_affiliate.user).post(url, {"notes": "Hello"}, format="json")

    assert response.status_code == 201
    membership = AffiliateProgramMembership.objects.get(affiliate=other_affiliate)
    assert (membership.program, membership.status) == (program, "pending")


# ---------------------------------------------------------------------------
# The affiliate's own record
# ---------------------------------------------------------------------------


def test_affiliate_edits_their_details_but_not_their_approval_or_identity(affiliate):
    Affiliate.objects.filter(pk=affiliate.pk).update(status="suspended")
    user_before = affiliate.user
    somebody_else = UserFactory(username="somebody-else")

    response = _client(user_before).patch(
        _url("affiliate", affiliate),
        {
            "status": "active",
            "user": somebody_else.pk,
            "payment_email": "new@customer.test.invalid",
        },
        format="json",
    )

    affiliate.refresh_from_db()
    assert (affiliate.status, affiliate.user) == ("suspended", user_before)
    # What they may change was saved, so the request as a whole was accepted.
    assert (response.status_code, affiliate.payment_email) == (200, "new@customer.test.invalid")


def test_affiliate_cannot_delete_their_record_and_with_it_the_payment_history(affiliate):
    response = _client(affiliate.user).delete(_url("affiliate", affiliate))

    assert Commission.objects.filter(affiliate=affiliate).exists()
    assert response.status_code == 403


def test_affiliates_can_only_reach_their_own_record(affiliate, other_affiliate, content_staff):
    for outsider in (other_affiliate.user, UserFactory(username="customer"), content_staff):
        client = _client(outsider)
        patched = client.patch(
            _url("affiliate", affiliate),
            {"payment_email": "theirs@customer.test.invalid"},
            format="json",
        )
        assert [client.get(_url("affiliate", affiliate)).status_code, patched.status_code] == [
            404,
            404,
        ]
        assert affiliate.payment_email not in client.get(_url("affiliate")).content.decode()

    affiliate.refresh_from_db()
    assert affiliate.payment_email == "affiliate@customer.test.invalid"


def test_marketing_roles_see_every_affiliate_and_only_full_access_deletes_one(
    affiliate, other_affiliate, marketing_viewer, marketing_manager
):
    listing = _client(marketing_viewer).get(_url("affiliate")).json()["results"]
    assert {row["id"] for row in listing} == {affiliate.pk, other_affiliate.pk}

    assert _client(marketing_viewer).delete(_url("affiliate", affiliate)).status_code == 403
    assert Affiliate.objects.filter(pk=affiliate.pk).exists()

    assert _client(marketing_manager).delete(_url("affiliate", affiliate)).status_code == 204
    assert not Affiliate.objects.filter(pk=affiliate.pk).exists()


# ---------------------------------------------------------------------------
# Links
# ---------------------------------------------------------------------------


def test_a_link_stays_with_its_affiliate_and_program(owner, program, affiliate, other_affiliate):
    better_program = Program.objects.create(
        name="Better", slug="better", merchant=owner, commission_value=Decimal("50.00")
    )
    link = Link.objects.create(
        affiliate=affiliate, program=program, destination_url="https://shop.example.com/a"
    )

    response = _client(affiliate.user).patch(
        _url("link", link),
        {"program": better_program.pk, "affiliate": other_affiliate.pk, "label": "Summer"},
        format="json",
    )

    link.refresh_from_db()
    assert (link.program, link.affiliate) == (program, affiliate)
    assert (response.status_code, link.label) == (200, "Summer")


@pytest.mark.parametrize("who", ["other_affiliate", "content_staff", "marketing_viewer"])
def test_links_of_an_affiliate_can_only_be_changed_with_full_marketing_access(
    request, program, affiliate, marketing_manager, who
):
    link = Link.objects.create(
        affiliate=affiliate, program=program, destination_url="https://shop.example.com/a"
    )
    caller = request.getfixturevalue(who)
    change = {"destination_url": "https://shop.example.com/b"}

    def change_and_delete(user):
        client = _client(user)
        changed = client.patch(_url("link", link), change, format="json")
        return changed.status_code, client.delete(_url("link", link)).status_code

    # Other people's links are not found rather than forbidden.
    assert change_and_delete(getattr(caller, "user", caller)) == (404, 404)
    link.refresh_from_db()
    assert link.destination_url == "https://shop.example.com/a"

    assert change_and_delete(marketing_manager) == (200, 204)
    assert not Link.objects.filter(pk=link.pk).exists()


def test_marketing_view_role_can_list_the_links_of_every_affiliate(
    program, affiliate, marketing_viewer
):
    link = Link.objects.create(
        affiliate=affiliate, program=program, destination_url="https://shop.example.com/a"
    )

    listing = _client(marketing_viewer).get(_url("link"))

    assert [row["id"] for row in listing.json()["results"]] == [link.pk]


def test_links_can_only_be_created_for_an_approved_program(owner, program, affiliate):
    not_approved = Program.objects.create(
        name="Not approved", slug="not-approved", merchant=owner, commission_value=5
    )
    client = _client(affiliate.user)

    def create(target):
        data = {"program": target.pk, "destination_url": "https://shop.example.com/a"}
        return client.post(_url("link"), data, format="json").status_code

    assert [create(not_approved), create(program)] == [400, 201]
    assert list(Link.objects.values_list("affiliate", "program")) == [(affiliate.pk, program.pk)]


# ---------------------------------------------------------------------------
# Payouts
# ---------------------------------------------------------------------------


@pytest.fixture
def payout(affiliate):
    return Payout.objects.create(
        affiliate=affiliate, amount=Decimal("10.00"), method="paypal", status="pending"
    )


@pytest.mark.parametrize("who", ["affiliate", "content_staff", "marketing_viewer"])
def test_payouts_can_only_be_changed_with_full_marketing_access(request, payout, who):
    caller = request.getfixturevalue(who)
    client = _client(getattr(caller, "user", caller))
    changes = {"amount": "70.00", "status": "completed"}

    responses = [
        client.patch(_url("payout", payout), changes, format="json"),
        client.put(
            _url("payout", payout),
            {"affiliate": payout.affiliate_id, "method": "paypal", **changes},
            format="json",
        ),
        client.delete(_url("payout", payout)),
    ]

    assert [r.status_code for r in responses] == [403, 403, 403]
    payout.refresh_from_db()
    assert (payout.amount, payout.status) == (Decimal("10.00"), "pending")


def test_marketing_full_role_can_update_and_delete_a_payout(marketing_manager, payout):
    client = _client(marketing_manager)

    response = client.patch(_url("payout", payout), {"reference": "TX-1"}, format="json")

    payout.refresh_from_db()
    assert (response.status_code, payout.reference) == (200, "TX-1")
    # Only once cancelled, which gives its commissions back
    assert client.delete(_url("payout", payout)).status_code == 409
    payout.cancel()
    assert client.delete(_url("payout", payout)).status_code == 204
    assert not Payout.objects.exists()


def test_affiliate_sees_their_own_payouts_and_nobody_elses(
    payout, other_affiliate, content_staff, marketing_viewer
):
    def listed(user):
        return [row["id"] for row in _client(user).get(_url("payout")).json()["results"]]

    assert listed(payout.affiliate.user) == [payout.pk]
    assert listed(other_affiliate.user) == []
    assert listed(UserFactory(username="customer")) == []
    assert listed(content_staff) == []
    assert listed(marketing_viewer) == [payout.pk]


def _request_payout(user, **data):
    return _client(user).post(_url("payout"), {"amount": "60.00", **data}, format="json")


def test_affiliate_can_request_a_payout_and_it_starts_out_pending(affiliate):
    response = _request_payout(affiliate.user, status="completed")

    assert response.status_code == 201
    payout = Payout.objects.get()
    assert (payout.affiliate, payout.amount, payout.status) == (
        affiliate,
        Decimal("60.00"),
        "pending",
    )


@pytest.mark.parametrize("who", ["other_affiliate", "content_staff", "marketing_viewer"])
def test_a_payout_cannot_be_requested_for_another_affiliate(request, affiliate, who):
    caller = request.getfixturevalue(who)

    response = _request_payout(getattr(caller, "user", caller), affiliate_id=affiliate.pk)

    assert not Payout.objects.exists()
    assert response.status_code == 400


def test_staff_who_are_affiliates_too_still_act_only_for_themselves(affiliate, content_staff):
    """A staff account with an affiliate profile passes the "has a profile" check."""
    Affiliate.objects.create(
        user=content_staff, payment_email="staff@customer.test.invalid", status="active"
    )

    response = _request_payout(content_staff, affiliate_id=affiliate.pk)

    assert not Payout.objects.exists()
    assert "affiliate_id" in response.json()


def test_marketing_full_role_can_request_a_payout_for_an_affiliate(affiliate, marketing_manager):
    response = _request_payout(marketing_manager, affiliate_id=affiliate.pk)

    assert response.status_code == 201
    assert Payout.objects.get().affiliate == affiliate


def test_affiliate_profiles_can_only_be_created_for_oneself_without_marketing_access(
    content_staff, marketing_manager
):
    customer = UserFactory(username="customer")
    data = {"user_id": customer.pk, "payment_email": "customer@customer.test.invalid"}

    refused = _client(content_staff).post(_url("affiliate"), data, format="json")
    assert refused.status_code == 400
    assert not Affiliate.objects.exists()

    created = _client(marketing_manager).post(_url("affiliate"), data, format="json")
    assert created.status_code == 201
    assert Affiliate.objects.get().user == customer

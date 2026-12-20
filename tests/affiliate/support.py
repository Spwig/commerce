"""Building blocks for the affiliate programme tests.

Commissions are given explicit creation and approval times, some days apart, so
"oldest first" is decided by those times and never by the order rows were
inserted in.
"""

from datetime import timedelta
from decimal import Decimal

from django import forms
from django.db.models import Sum
from django.test import Client
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from affiliate.models import Affiliate, AffiliateProgramMembership, Commission, Payout, Program
from tests.factories import OrderFactory, UserFactory
from tests.rbac.conftest import MODEL_BACKEND

CLAIMING = ("pending", "processing", "completed")


def make_program(merchant, *, minimum="0.00", **fields):
    fields.setdefault("name", "Partners")
    fields.setdefault("commission_value", Decimal("10.00"))
    return Program.objects.create(merchant=merchant, minimum_payout=Decimal(minimum), **fields)


def make_affiliate(username, program, **fields):
    """An active affiliate approved for ``program``."""
    fields.setdefault("payment_email", f"{username}-payments@customer.test.invalid")
    affiliate = Affiliate.objects.create(
        user=UserFactory(username=username, email=f"{username}@customer.test.invalid"),
        status="active",
        **fields,
    )
    AffiliateProgramMembership.objects.create(
        affiliate=affiliate, program=program, status="approved"
    )
    return affiliate


def add_commission(affiliate, program, amount, *, days_ago, status="approved", order=None):
    """A commission earned ``days_ago`` days ago, approved an hour later."""
    created = timezone.now() - timedelta(days=days_ago)
    return Commission.objects.create(
        affiliate=affiliate,
        program=program,
        order=order or OrderFactory(),
        amount=Decimal(amount),
        status=status,
        created_at=created,
        approved_at=created + timedelta(hours=1) if status in ("approved", "paid") else None,
    )


def api_client(user=None):
    client = APIClient()
    if user is not None:
        client.force_login(user, backend=MODEL_BACKEND)
    return client


def browser(user):
    """A test client signed in to the admin as ``user`` with a password."""
    client = Client()
    client.force_login(user, backend=MODEL_BACKEND)
    return client


def payouts_url(payout=None):
    if payout is None:
        return reverse("affiliate_api:payout-list")
    return reverse("affiliate_api:payout-detail", args=[payout.pk])


def ask_for_payout(user, amount=None, **data):
    """Request a payout through the API, as the affiliate does from the portal."""
    if amount is not None:
        data["amount"] = amount
    return api_client(user).post(payouts_url(), data, format="json")


def refund_order(order):
    """Refund an order the way the refund service records it."""
    order.payment_status = "refunded"
    order.save()


def ids(queryset_or_list):
    return {obj.pk for obj in queryset_or_list}


def total(commissions):
    return sum((c.amount for c in commissions), Decimal("0.00"))


def assert_affiliate_invariants(affiliate, *, paid_when_completed=True, conserved=True):
    """The affiliate payment invariants, for one affiliate.

    - A payout that is pending, processing or completed is for exactly the
      commissions linked to it, and no commission is in two such payouts.
    - The commissions of a completed payout are paid.
    - What was earned is what is outstanding plus what was paid, and nothing
      outstanding is negative.
    - With ``conserved``, every earned commission is either still available or in
      exactly one such payout: the same money is never counted twice. (A payout
      already sent keeps a commission refunded since: the provider pays the
      amount it was sent for.)
    - With ``paid_when_completed``, the commissions marked paid come to what the
      completed payouts paid. (Payouts made by generate_payouts mark theirs
      paid when they are created, before they complete.)
    """
    from affiliate.services.payouts import available_for_payout

    claiming = list(Payout.objects.filter(affiliate=affiliate, status__in=CLAIMING))
    seen = set()
    for payout in claiming:
        linked = list(payout.commissions.all())
        assert payout.amount == total(linked), (
            f"payout #{payout.pk} is for {payout.amount} but its commissions come to "
            f"{total(linked)}"
        )
        assert not (seen & ids(linked)), f"payout #{payout.pk} shares a commission"
        seen |= ids(linked)
        if payout.status == "completed":
            assert {c.status for c in linked} <= {"paid"}, f"payout #{payout.pk} left some unpaid"

    summary = affiliate.get_balance_summary()
    assert summary["total_earned"] == summary["outstanding_balance"] + summary["total_paid"]
    assert summary["outstanding_balance"] >= 0
    # The same, counted from the commissions themselves
    by_status = {
        status: total(Commission.objects.filter(affiliate=affiliate, status=status))
        for status in ("approved", "paid")
    }
    assert summary["total_earned"] == by_status["approved"] + by_status["paid"]
    assert summary["outstanding_balance"] == by_status["approved"]
    assert available_for_payout(affiliate) >= 0

    if conserved:
        earned = by_status["approved"] + by_status["paid"]
        claimed = sum((payout.amount for payout in claiming), Decimal("0.00"))
        assert available_for_payout(affiliate) + claimed == earned

    if paid_when_completed:
        assert summary["total_paid"] == paid_out(affiliate)


def paid_out(affiliate):
    """What the affiliate's completed payouts came to."""
    return Payout.objects.filter(affiliate=affiliate, status="completed").aggregate(
        total=Sum("amount")
    )["total"] or Decimal("0.00")


def form_data(response):
    """What a browser posts back, unchanged, for the admin change form in ``response``.

    Taken from the forms the page was rendered with, inlines and their
    management forms included, so a test changes only what it means to.
    """
    data = {}

    def add(form):
        for name, field in form.fields.items():
            key = form.add_prefix(name)
            value = form[name].value()
            if isinstance(field, forms.BooleanField):
                if value:
                    data[key] = "on"
            elif value is None:
                data[key] = ""
            elif isinstance(value, list | tuple):
                data[key] = [str(item) for item in value]
            else:
                data[key] = str(value)

    add(response.context["adminform"].form)
    for inline in response.context["inline_admin_formsets"]:
        formset = inline.formset
        add(formset.management_form)
        for form in formset.forms:
            add(form)
    return data


def admin_messages(response):
    return [str(message) for message in response.context["messages"]]


def run_admin_action(client, model, action, objects):
    """Run a change-list action of the admin for ``objects``, following the redirect."""
    url = reverse(f"admin:affiliate_{model}_changelist")
    return client.post(
        url,
        {"action": action, "_selected_action": [obj.pk for obj in objects]},
        follow=True,
    )

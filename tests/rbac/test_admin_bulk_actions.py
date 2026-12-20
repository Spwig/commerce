"""
Bulk actions on the admin list pages follow the role, not just the list.

Being able to open a list is "view" access. An action changes the rows, so it needs
more, unless it says that it only reads (``@admin.action(permissions=["view"])``):

* normally the model's "change" permission,
* for a model that no role category can grant "change" on (a webhook delivery is
  never edited, but it can be sent again), "full" access to a category the model can
  be viewed in.

The rule lives in ``staff_roles.admin_gates.require_change_permission_for_actions``
and ``staff_roles.services.can_act_on_model``.
"""

from types import SimpleNamespace

import pytest
from django.contrib import admin
from django.contrib.admin import ModelAdmin
from django.urls import reverse
from djmoney.money import Money

from accounts.models import CustomerProfile
from customers.models import AbandonedCart
from loyalty.models import LoyaltyMember
from referrals.tests.factories import create_referral_reward
from staff_roles.admin_gates import require_change_permission_for_actions
from staff_roles.categories import PERMISSION_CATEGORIES
from tests.factories import CartFactory, OrderFactory, UserFactory, VoucherFactory
from webhooks.models import WebhookDelivery, WebhookEndpoint

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integrity,
    pytest.mark.usefixtures("no_background_work"),
]

CUSTOMER_EMAIL = "jane.private@customer.test.invalid"

# The actions that "view" access is enough for. They must not change anything.
READ_ONLY_ACTIONS = {
    ("accounts.CommunicationPreference", "export_preferences_csv"),
    ("accounts.CommunicationPreference", "export_preferences_json"),
    ("accounts.CustomerProfile", "export_customer_data"),
    ("catalog.DigitalAsset", "export_asset_report"),
    ("catalog.StockItem", "export_stock_report"),
    ("loyalty.LoyaltyMember", "export_to_csv"),
    ("page_builder.PageTemplate", "export_templates"),
    ("vouchers.VoucherCode", "export_vouchers"),
    ("vouchers.VoucherCode", "export_vouchers_xlsx"),
}


def _run(client, obj, action, **extra):
    """Submit ``action`` for ``obj`` from its list page, as the browser would."""
    opts = obj._meta
    return client.post(
        reverse(f"admin:{opts.app_label}_{opts.model_name}_changelist"),
        {"action": action, "_selected_action": [obj.pk], **extra},
    )


def _view_only(category):
    """May look at ``category`` but not change it.

    Also holds an unrelated category at full. Without one the user would be read-only
    everywhere, and AdminReadOnlyMiddleware would answer every admin POST itself.
    """
    unrelated = "content" if category != "content" else "media"
    return {unrelated: "full", category: "view"}


# ---------------------------------------------------------------------------
# Every action of every list
# ---------------------------------------------------------------------------


def _lists(rf, user):
    """(label, all actions, offered actions) for every list ``user`` can open.

    Without ``delete_selected``, which Django ties to the delete permission.
    """
    request = rf.get("/en/admin/")
    request.user = user
    for model, model_admin in admin.site._registry.items():
        if model_admin.has_view_permission(request):
            registered = {name for _func, name, _label in model_admin._get_base_actions()}
            offered = set(model_admin.get_actions(request))
            yield (
                model._meta.label,
                registered - {"delete_selected"},
                offered - {"delete_selected"},
            )


def test_view_access_to_everything_offers_only_the_actions_that_read(rf, staff_with_role):
    viewer = staff_with_role("viewer", dict.fromkeys(PERMISSION_CATEGORIES, "view"))
    lists = list(_lists(rf, viewer))

    offered = {(label, name) for label, _registered, names in lists for name in names}

    assert offered <= READ_ONLY_ACTIONS
    assert sum(len(registered) for _label, registered, _offered in lists) >= 100


# Actions only the owner is offered: they hand out secrets
OWNER_ONLY_ACTIONS = {"export_license_keys", "export_pool_keys"}


@pytest.mark.parametrize("category", PERMISSION_CATEGORIES)
def test_full_access_to_a_category_offers_every_action_of_its_lists(rf, staff_with_role, category):
    manager = staff_with_role(f"{category}-manager", {category: "full"})

    missing = {
        label: all_ - offered - OWNER_ONLY_ACTIONS for label, all_, offered in _lists(rf, manager)
    }

    assert {label: names for label, names in missing.items() if names} == {}


def test_the_owner_is_offered_every_action_even_on_lists_that_cannot_be_edited(rf, owner):
    missing = {label: all_ - offered for label, all_, offered in _lists(rf, owner)}

    assert {label: names for label, names in missing.items() if names} == {}


def test_installing_the_rule_twice_changes_nothing():
    """``AppConfig.ready()`` may run more than once."""
    installed = ModelAdmin._filter_actions_by_permissions

    require_change_permission_for_actions()

    assert ModelAdmin._filter_actions_by_permissions is installed


# ---------------------------------------------------------------------------
# Models with a "change" permission
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "categories, paid",
    [
        (_view_only("orders"), False),
        ({"content": "full"}, False),
        ({"orders": "full"}, True),
    ],
    ids=["orders-view", "unrelated", "orders-full"],
)
def test_marking_an_order_as_paid_needs_full_order_access(
    signed_in, staff_with_role, categories, paid
):
    order = OrderFactory()

    _run(signed_in(staff_with_role("clerk", categories)), order, "mark_as_paid", _confirmed="1")

    order.refresh_from_db()
    assert order.payment_status == ("paid" if paid else "unpaid")


@pytest.mark.parametrize(
    "categories, erased",
    [(_view_only("users"), False), ({"users": "full"}, True)],
    ids=["users-view", "users-full"],
)
def test_erasing_a_customer_needs_full_access_to_users(
    signed_in, staff_with_role, categories, erased
):
    customer = UserFactory(username="jane", email=CUSTOMER_EMAIL)

    _run(signed_in(staff_with_role("hr", categories)), customer, "anonymise_customers")

    customer.refresh_from_db()
    assert (customer.email != CUSTOMER_EMAIL, not customer.is_active) == (erased, erased)


# ---------------------------------------------------------------------------
# Models that can be acted on but not edited
# ---------------------------------------------------------------------------


@pytest.fixture
def rows(monkeypatch, no_background_work):
    """One row of each such model, and the emails the actions would queue."""
    emails = []
    monkeypatch.setattr(
        "email_system.services.email_sender.EmailSendingService.queue_email",
        lambda *args, **kwargs: emails.append(kwargs["to_email"]),
    )
    monkeypatch.setattr("referrals.services.rewards.send_reward_issued_email", lambda reward: None)
    customer = UserFactory(username="jane", email=CUSTOMER_EMAIL)
    endpoint = WebhookEndpoint.objects.create(
        name="Warehouse", url="https://warehouse.example.com/hook", events=["order.created"]
    )
    cart = AbandonedCart.objects.create(
        user=customer,
        cart=CartFactory(user=customer),
        total_items=1,
        total_value=Money(50, "USD"),
    )
    delivery = WebhookDelivery.objects.create(
        endpoint=endpoint,
        event_type="order.created",
        payload={},
        status=WebhookDelivery.Status.FAILED,
    )
    pending = create_referral_reward(customer=customer, status="pending")
    issued = create_referral_reward(
        attribution=pending.attribution,
        customer=customer,
        recipient_type="referee",
        status="issued",
    )
    no_background_work.reset_mock()
    return SimpleNamespace(
        emails=emails,
        dispatched=no_background_work,
        delivery=delivery,
        cart=cart,
        pending_reward=pending,
        issued_reward=issued,
    )


def _status(reward):
    return type(reward).objects.get(pk=reward.pk).status


# name -> (category, request, effect)
ACTIONS = {
    "retry a webhook delivery": (
        "settings",
        lambda c, rows: _run(c, rows.delivery, "retry_deliveries"),
        lambda rows: str(rows.delivery.pk) in str(rows.dispatched.call_args_list),
    ),
    "issue a referral reward": (
        "marketing",
        lambda c, rows: _run(c, rows.pending_reward, "issue_rewards"),
        lambda rows: _status(rows.pending_reward) == "issued",
    ),
    "revoke a referral reward": (
        "marketing",
        lambda c, rows: _run(c, rows.issued_reward, "revoke_rewards"),
        lambda rows: _status(rows.issued_reward) == "revoked",
    ),
    "mark an abandoned cart as recovered": (
        "customers",
        lambda c, rows: _run(c, rows.cart, "mark_as_recovered"),
        lambda rows: AbandonedCart.objects.get(pk=rows.cart.pk).recovered,
    ),
    "email the customer of an abandoned cart": (
        "customers",
        lambda c, rows: _run(c, rows.cart, "send_recovery_email"),
        lambda rows: rows.emails == [CUSTOMER_EMAIL],
    ),
}


@pytest.mark.parametrize("name", ACTIONS)
@pytest.mark.parametrize("who", ["category-full", "owner"])
def test_full_access_to_the_category_is_enough(signed_in, staff_with_role, owner, rows, name, who):
    category, send, took_effect = ACTIONS[name]
    user = owner if who == "owner" else staff_with_role("manager", {category: "full"})
    assert not took_effect(rows)

    send(signed_in(user), rows)

    assert took_effect(rows)


@pytest.mark.parametrize("name", ACTIONS)
@pytest.mark.parametrize("role", ["category-view", "every-other-category"])
def test_view_access_or_full_access_elsewhere_is_not(signed_in, staff_with_role, rows, name, role):
    category, send, took_effect = ACTIONS[name]
    categories = (
        _view_only(category)
        if role == "category-view"
        else dict.fromkeys(set(PERMISSION_CATEGORIES) - {category}, "full")
    )

    send(signed_in(staff_with_role("outsider", categories)), rows)

    assert not took_effect(rows)


# ---------------------------------------------------------------------------
# Actions that only read
# ---------------------------------------------------------------------------


@pytest.fixture
def exports(db):
    """name -> (category, row, action, what the file must contain)"""
    jane = UserFactory(username="jane", email=CUSTOMER_EMAIL)
    profile, _created = CustomerProfile.objects.get_or_create(user=jane)
    member, _created = LoyaltyMember.objects.get_or_create(customer=jane)
    voucher = VoucherFactory(code="GATES-10")
    return {
        "customers": ("customers", profile, "export_customer_data", CUSTOMER_EMAIL),
        "loyalty members": ("marketing", member, "export_to_csv", CUSTOMER_EMAIL),
        "vouchers": ("marketing", voucher, "export_vouchers", voucher.code),
    }


@pytest.mark.parametrize("name", ["customers", "loyalty members", "vouchers"])
def test_view_access_can_export_a_list_and_no_other_category_can(
    signed_in, staff_with_role, exports, name
):
    category, row, action, content = exports[name]
    others = dict.fromkeys(set(PERMISSION_CATEGORIES) - {category}, "full")

    refused = _run(signed_in(staff_with_role("outsider", others)), row, action)
    assert content not in refused.content.decode()
    assert refused.status_code == 403

    exported = _run(signed_in(staff_with_role("viewer", _view_only(category))), row, action)
    assert exported["Content-Type"].startswith("text/csv")
    assert content in exported.content.decode()

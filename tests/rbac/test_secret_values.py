"""
Looking at a list is not a way to obtain somebody else's credentials.

Some rows that staff may look at contain a value that works like a key: the hash of a
password, the token of an invitation, the link in a password reset email, a sign-in
code in a text message. Such a value is neither shown to staff nor usable as a filter,
because a filter answers questions about it. The owner is not restricted.

API tokens have their own tests in ``test_users_role_limits.py``.
"""

from datetime import timedelta
from types import SimpleNamespace

import pytest
from django.contrib.admin import ModelAdmin
from django.urls import reverse
from django.utils import timezone

from accounts.models import StaffMember
from admin_api.models import StaffInvitation
from core.models import APIToken
from email_system.admin import CREDENTIAL_TEMPLATE_TYPES
from email_system.models import EmailOutbox
from sms_system.models import SMSOutbox, SMSTemplate
from staff_roles.admin_gates import block_secret_lookups
from tests.factories import EmailAccountFactory, EmailOutboxFactory
from tests.rbac.test_users_role_limits import _filled_in

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integrity,
    pytest.mark.usefixtures("no_background_work"),
]

XHR = {"HTTP_X_REQUESTED_WITH": "XMLHttpRequest"}


def _admin_url(obj_or_model, page):
    opts = obj_or_model._meta
    args = [obj_or_model.pk] if page == "change" else []
    return reverse(f"admin:{opts.app_label}_{opts.model_name}_{page}", args=args)


# ---------------------------------------------------------------------------
# Filters in the address of a list page
# ---------------------------------------------------------------------------


@pytest.fixture
def rows(owner):
    """One row of each list, with a known secret."""
    StaffInvitation.objects.create(
        email="newcomer@staff.test.invalid",
        token="inv" + "i" * 40,
        expires_at=timezone.now() + timedelta(days=7),
    )
    APIToken.objects.create(
        name="Integration", token="abc" + "q" * 40, token_type="custom", created_by=owner
    )
    EmailOutboxFactory(template_type="password_reset", html_body="<p>link-to-reset</p>")
    return SimpleNamespace(owner=owner, owner_hash=owner.password)


# list -> (model, category, lookup, the beginning of the real value)
SECRET_LOOKUPS = {
    "API tokens": (APIToken, "users", "token__startswith", lambda rows: "abcq"),
    "the creator of an API token": (
        APIToken,
        "users",
        "created_by__password__startswith",
        lambda rows: rows.owner_hash[:30],
    ),
    "staff members": (
        StaffMember,
        "users",
        "password__startswith",
        lambda rows: rows.owner_hash[:30],
    ),
    "invitations": (StaffInvitation, "users", "token__startswith", lambda rows: "invi"),
    "email outbox": (EmailOutbox, "email", "html_body__icontains", lambda rows: "link-to-reset"),
}


def _answer(client, model, **query):
    """What the caller learns from a filtered list: the kind of answer and the rows."""
    response = client.get(_admin_url(model, "changelist"), query)
    found = response.context["cl"].result_count if response.status_code == 200 else None
    return response.status_code, response.headers.get("Location"), found


@pytest.mark.parametrize("name", SECRET_LOOKUPS)
@pytest.mark.parametrize("level", ["view", "full"])
def test_lists_cannot_be_filtered_by_a_secret(signed_in, staff_with_role, rows, name, level):
    model, category, lookup, secret = SECRET_LOOKUPS[name]
    client = signed_in(staff_with_role("reader", {category: level}))
    assert _answer(client, model)[0] == 200, "the list itself is open"

    matching = _answer(client, model, **{lookup: secret(rows)})
    not_matching = _answer(client, model, **{lookup: "no-such-value"})

    assert matching == not_matching
    assert matching[2] is None


@pytest.mark.parametrize("name", sorted(set(SECRET_LOOKUPS) - {"the creator of an API token"}))
def test_a_superuser_can_filter_by_any_field_of_the_model(signed_in, owner, rows, name):
    """Of the model itself: Django follows a relation only if the list offers it."""
    model, _category, lookup, secret = SECRET_LOOKUPS[name]
    client = signed_in(owner)

    assert _answer(client, model, **{lookup: secret(rows)}) == (200, None, 1)
    assert _answer(client, model, **{lookup: "no-such-value"}) == (200, None, 0)


def test_the_user_list_never_filters_by_password(signed_in, staff_with_role, owner):
    """Django's own rule for this list, which includes superusers."""
    url = reverse("admin:auth_user_changelist")
    for user in (staff_with_role("reader", {"users": "full"}), owner):
        client = signed_in(user)
        answers = {
            (r.status_code, r.headers.get("Location"))
            for r in (
                client.get(url, {"password__startswith": guess})
                for guess in (owner.password[:30], "no-such-value")
            )
        }
        assert len(answers) == 1
        assert answers != {(200, None)}


@pytest.mark.parametrize(
    "model, category, query, found",
    [
        (APIToken, "users", {"is_active__exact": "1"}, 1),
        (APIToken, "users", {"is_active__exact": "0"}, 0),
        (APIToken, "users", {"token_type__exact": "custom"}, 1),
        (APIToken, "users", {"created_at__gte": "2020-01-01 00:00:00+00:00"}, 1),
        (StaffInvitation, "users", {"is_accepted__exact": "0"}, 1),
        (StaffMember, "users", {"is_active__exact": "0"}, 0),
        (EmailOutbox, "email", {"template_type__exact": "password_reset"}, 1),
        (EmailOutbox, "email", {"template_type__exact": "order_confirmation"}, 0),
        (EmailOutbox, "email", {"queued_at__gte": "2090-01-01 00:00:00+00:00"}, 0),
    ],
)
def test_ordinary_filters_work_for_staff(
    signed_in, staff_with_role, rows, model, category, query, found
):
    client = signed_in(staff_with_role("reader", {category: "view"}))

    assert _answer(client, model, **query) == (200, None, found)


def test_installing_the_filter_rule_twice_changes_nothing():
    """``AppConfig.ready()`` may run more than once."""
    installed = ModelAdmin.lookup_allowed

    block_secret_lookups()

    assert ModelAdmin.lookup_allowed is installed


# ---------------------------------------------------------------------------
# Email outbox
# ---------------------------------------------------------------------------

# Untyped messages could be anything, so they count as confidential.
CONFIDENTIAL = sorted(CREDENTIAL_TEMPLATE_TYPES | {""})


def _message(template_type):
    return EmailOutboxFactory(
        template_type=template_type,
        to_email="jane@customer.test.invalid",
        html_body="<p>html-for-the-recipient</p>",
        text_body="text-for-the-recipient",
    )


def _reads_the_body(client, message):
    page = client.get(_admin_url(message, "change"))
    assert page.status_code == 200
    html = page.content.decode()
    assert message.subject in html
    return "html-for-the-recipient" in html, "text-for-the-recipient" in html


def test_the_confidential_message_types_include_the_obvious_ones():
    assert {
        "email_verification",
        "gift_card_delivery",
        "password_reset",
        "staff_invitation",
    } <= CREDENTIAL_TEMPLATE_TYPES


@pytest.mark.parametrize("template_type", CONFIDENTIAL)
@pytest.mark.parametrize("level", ["view", "full"])
def test_staff_see_that_a_confidential_email_was_sent_but_not_its_text(
    signed_in, staff_with_role, owner, template_type, level
):
    message = _message(template_type)
    client = signed_in(staff_with_role("mail", {"email": level}))

    assert _reads_the_body(client, message) == (False, False)
    listing = client.get(reverse("email_system_admin:outbox_filter"), **XHR).json()["html"]
    assert message.subject in listing
    assert "for-the-recipient" not in listing

    assert _reads_the_body(signed_in(owner), message) == (True, True)


@pytest.mark.parametrize("level", ["view", "full"])
def test_staff_can_read_other_emails(signed_in, staff_with_role, level):
    client = signed_in(staff_with_role("mail", {"email": level}))

    assert _reads_the_body(client, _message("order_confirmation")) == (True, True)


def test_email_full_role_can_redirect_an_order_email_but_not_a_confidential_one(
    signed_in, staff_with_role
):
    client = signed_in(staff_with_role("mail", {"email": "full"}))
    ordinary = _message("order_confirmation")
    form = client.get(_admin_url(ordinary, "change"))
    data = _filled_in(form, to_email="new@customer.test.invalid", account=EmailAccountFactory().pk)

    saved = client.post(_admin_url(ordinary, "change"), data)
    assert saved.status_code == 302, saved.context["adminform"].form.errors
    ordinary.refresh_from_db()
    assert ordinary.to_email == "new@customer.test.invalid"

    for template_type in CONFIDENTIAL:
        message = _message(template_type)
        response = client.post(_admin_url(message, "change"), data)
        message.refresh_from_db()
        assert (response.status_code, message.to_email) == (403, "jane@customer.test.invalid")


# ---------------------------------------------------------------------------
# SMS outbox
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "template_type, masked",
    [("verification_code", True), ("password_reset", True), (None, True), ("marketing", False)],
)
def test_sign_in_codes_are_masked_in_the_sms_outbox(
    signed_in, staff_with_role, django_site, template_type, masked
):
    template = template_type and SMSTemplate.objects.create(
        template_type=template_type, name="Gates template", message="{code}"
    )
    sms = SMSOutbox.objects.create(
        site=django_site, template=template, phone="+6500000001", message="Use 482913 today"
    )
    client = signed_in(staff_with_role("mail", {"email": "view"}))
    shown, hidden = ("Use •••• today", "482913") if masked else ("Use 482913 today", "••••")

    listing = client.get(reverse("sms_system:outbox_filter"), **XHR).json()["html"]
    page = client.get(_admin_url(sms, "change")).content.decode()

    for html in (listing, page):
        assert shown in html
        assert hidden not in html


def test_the_sms_outbox_is_searched_by_phone_number_not_by_text(
    signed_in, staff_with_role, django_site
):
    SMSOutbox.objects.create(site=django_site, phone="+6500000001", message="Use 482913 today")
    client = signed_in(staff_with_role("mail", {"email": "view"}))

    def found(text):
        listing = client.get(reverse("sms_system:outbox_filter"), {"search": text}, **XHR)
        return listing.json()["count"], _answer(client, SMSOutbox, q=text)[2]

    assert found("6500000001") == (1, 1)
    assert found("482913") == (0, 0)


# ---------------------------------------------------------------------------
# Staff invitations
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("level", ["view", "full"])
def test_the_token_of_an_invitation_is_for_the_invited_person(
    signed_in, staff_with_role, owner, rows, level
):
    """Whoever holds it can accept the invitation and receives its roles."""
    invitation = StaffInvitation.objects.get()

    def page(user):
        response = signed_in(user).get(_admin_url(invitation, "change"))
        assert response.status_code == 200
        assert invitation.email in response.content.decode()
        return response.content.decode()

    assert invitation.token not in page(staff_with_role("hr", {"users": level}))
    assert invitation.token in page(owner)

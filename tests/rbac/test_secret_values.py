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
from unittest import mock

import pytest
from django.contrib.admin import ModelAdmin
from django.urls import reverse
from django.utils import timezone

from accounts.models import StaffMember
from admin_api.models import StaffInvitation
from core.models import APIToken
from email_marketing.models import MESSAGE_TYPE_CHOICES
from email_system.admin import BODY_VISIBLE_TEMPLATE_TYPES, CREDENTIAL_TEMPLATE_TYPES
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

# Untyped messages could be anything, so they count as confidential. So does a type nobody
# has checked yet.
CONFIDENTIAL = sorted(CREDENTIAL_TEMPLATE_TYPES | {"", "a_type_added_later"})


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
        # Licence keys and download links (reported by a researcher in 1.9.1)
        "digital_product_delivery",
        "digital_product_license_key",
    } <= CREDENTIAL_TEMPLATE_TYPES
    assert not BODY_VISIBLE_TEMPLATE_TYPES & CREDENTIAL_TEMPLATE_TYPES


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

    for template_type in sorted(BODY_VISIBLE_TEMPLATE_TYPES):
        assert _reads_the_body(client, _message(template_type)) == (True, True)


def test_email_full_role_cannot_readdress_any_email(signed_in, staff_with_role):
    """An order confirmation counts as confidential: it can carry the guest's link to an account.

    An ordinary email can't be readdressed either: queued again to someone else, its
    unsubscribe and preference links would reach them with their tokens.
    """
    client = signed_in(staff_with_role("mail", {"email": "full"}))
    ordinary = _message("back_in_stock")
    form = client.get(_admin_url(ordinary, "change"))
    data = _filled_in(form, to_email="new@customer.test.invalid", account=EmailAccountFactory().pk)

    saved = client.post(_admin_url(ordinary, "change"), data)
    assert saved.status_code == 302, saved.context["adminform"].form.errors
    ordinary.refresh_from_db()
    assert ordinary.to_email == "jane@customer.test.invalid"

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
    # Every store already has a verification code template, so replace it rather than add one
    template = (
        template_type
        and SMSTemplate.objects.update_or_create(
            template_type=template_type, defaults={"name": "Gates template", "message": "{code}"}
        )[0]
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


# ---------------------------------------------------------------------------
# Counted links (a reviewer found reset links readable this way, before 1.9.2)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("template_type", "counted"),
    [
        ("password_reset", False),
        ("order_confirmation", False),
        ("account_welcome", False),
        ("newsletter", True),
        ("loyalty_birthday_bonus", True),
    ],
)
def test_links_are_only_counted_in_emails_without_secrets(template_type, counted):
    from email_system.services.template_renderer import TemplateRenderer
    from email_system.services.tracking_service import TrackingService

    renderer = TemplateRenderer()
    renderer.theme_service = mock.Mock(generate_theme_css=lambda: "", get_email_context=lambda: {})
    template = SimpleNamespace(template_type=template_type, html_content="<mjml></mjml>")
    steps = {
        "_validate_context": None,
        "_get_site_logo_context": {},
        "_get_site_settings_context": {},
        "_render_subject": "Subject",
        "_mjml_to_html": '<p><a href="https://shop.test/reset/the-token/">Reset</a></p>',
        "_render_plain_text": "text",
    }
    with (
        mock.patch.multiple(
            renderer, **{name: mock.Mock(return_value=v) for name, v in steps.items()}
        ),
        mock.patch.object(
            TrackingService,
            "add_tracking",
            autospec=True,
            side_effect=lambda _self, html, _id, count_clicks=True: html,
        ) as add,
    ):
        renderer.render_template(
            template, {}, email_outbox_id="00000000-0000-0000-0000-000000000001"
        )
    # Opens and campaigns are counted for every email; only the links differ
    assert add.called
    assert add.call_args.kwargs["count_clicks"] is counted


def test_an_email_with_secrets_still_counts_opens():
    from email_system.services.tracking_service import TrackingService

    service = TrackingService()
    html = (
        '<body><a href="https://shop.test/reset/the-token/">Reset</a>'
        '<a href="https://shop.test/products/">Shop</a></body>'
    )
    with (
        mock.patch.object(service, "_attribution_campaign", return_value="spring"),
        mock.patch.object(
            service, "_get_absolute_url", side_effect=lambda path: f"https://shop.test{path}"
        ),
    ):
        direct = service.add_tracking(
            html, "00000000-0000-0000-0000-000000000001", count_clicks=False
        )
        counted = service.add_tracking(html, "00000000-0000-0000-0000-000000000001")

    assert "/track/open/" in direct
    # Its links stay as written: an attributed link would store its landing page, token and all
    assert 'href="https://shop.test/reset/the-token/"' in direct
    assert "utm_" not in direct
    assert "/track/click/" in counted
    assert "utm_campaign%3Dspring" in counted  # inside the counted link


@pytest.mark.parametrize("message_type", [value for value, _label in MESSAGE_TYPE_CHOICES])
def test_clicks_are_counted_for_every_campaign_type(message_type):
    from email_system.confidential import may_count_clicks

    assert may_count_clicks(message_type)


def test_preference_links_are_never_counted():
    from email_system.services.tracking_service import TrackingService

    service = TrackingService()
    html = '<a href="https://shop.test/api/blog/preferences/the-token/">Preferences</a>'
    with mock.patch.object(
        service, "_get_absolute_url", side_effect=lambda path: f"https://shop.test{path}"
    ):
        counted = service.add_tracking(html, "00000000-0000-0000-0000-000000000001")

    assert "/track/click/" not in counted
    assert 'href="https://shop.test/api/blog/preferences/the-token/"' in counted


@pytest.mark.parametrize("level", ["view", "full"])
def test_staff_dont_see_a_link_that_was_clicked_in_a_confidential_email(
    signed_in, staff_with_role, owner, level
):
    from email_system.models import EmailEvent

    secret_link = "https://shop.test/reset/abc/the-token/"
    event = EmailEvent.objects.create(
        email=_message("password_reset"),
        event_type="clicked",
        occurred_at=timezone.now(),
        event_data={"url": secret_link},
    )
    url = reverse("admin:email_system_emailevent_change", args=[event.pk])
    client = signed_in(staff_with_role("mail", {"email": level}))

    page = client.get(url)
    assert page.status_code == 200 and "the-token" not in page.content.decode()
    listing = client.get(
        reverse("admin:email_system_emailevent_changelist") + "?event_data__url__contains=the"
    )
    assert "the-token" not in listing.content.decode()
    assert "the-token" in signed_in(owner).get(url).content.decode()


# ---------------------------------------------------------------------------
# Licence keys in the catalog
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("level", ["view", "full"])
def test_staff_see_only_the_end_of_a_licence_key(signed_in, staff_with_role, owner, level):
    from catalog.models import LicenseKey

    key = LicenseKey.objects.create(key="SECRET-KEY-PART-9F3A")
    client = signed_in(staff_with_role("catalog-staff", {"catalog": level}))

    listing = client.get(reverse("admin:catalog_licensekey_changelist")).content.decode()
    page = client.get(_admin_url(key, "change")).content.decode()
    for html in (listing, page):
        assert "SECRET-KEY-PART" not in html and "9F3A" in html
    export = client.post(
        reverse("admin:catalog_licensekey_changelist"),
        {"action": "export_license_keys", "_selected_action": [key.pk]},
    )
    assert "SECRET-KEY-PART" not in export.content.decode()

    assert (
        "SECRET-KEY-PART-9F3A" in signed_in(owner).get(_admin_url(key, "change")).content.decode()
    )


@pytest.mark.parametrize("level", ["view", "full"])
def test_staff_cannot_rebuild_a_licence_key_by_guessing(signed_in, staff_with_role, owner, level):
    from catalog.models import ExternalLicenseSync, LicenseKey, LicenseProvider

    key = LicenseKey.objects.create(key="SECRET-KEY-PART-9F3A")
    client = signed_in(staff_with_role("catalog-staff", {"catalog": level}))
    keys = reverse("admin:catalog_licensekey_changelist")
    xhr = {"HTTP_X_REQUESTED_WITH": "XMLHttpRequest"}

    # Part of a key finds nothing; the whole key still finds it
    for url in (f"{keys}?q=SECRET-K", f"{keys}?key__startswith=SECRET"):
        assert "9F3A" not in client.get(url).content.decode()
    assert "9F3A" in client.get(f"{keys}?q=SECRET-KEY-PART-9F3A").content.decode()
    ajax = client.get(reverse("catalog_admin:filter_license_keys") + "?search=SECRET", **xhr)
    assert ajax.json()["count"] == 0

    provider = LicenseProvider.objects.create(name="Provider", provider_type="custom")
    ExternalLicenseSync.objects.create(license_key=key, provider=provider, external_id="x1")
    syncs = client.get(reverse("admin:catalog_externallicensesync_changelist")).content.decode()
    assert "SECRET-KEY" not in syncs

    from django.contrib import admin
    from django.test import RequestFactory

    from catalog.models import LicensePool

    pool_admin = admin.site._registry[LicensePool]
    request = RequestFactory().get("/")
    request.user = staff_with_role("pool-staff", {"catalog": "full"})
    assert "export_pool_keys" not in pool_admin.get_actions(request)
    request.user = owner
    assert "export_pool_keys" in pool_admin.get_actions(request)

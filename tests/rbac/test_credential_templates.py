"""Only the owner changes the templates of emails that carry credentials.

Whoever can change a password reset template can send the reset link, the owner's
included, wherever they like; the same goes for every email with a sign-in link, an
invitation, a key or another link with a token. Staff with full Email access may look at
those templates and preview them, but not change them anywhere: the template editor and
its translations, cloning, activating, deleting, restoring, AI translation, and the
Django admin. Nor may they readdress or refill a scheduled email.
"""

from datetime import timedelta
from types import SimpleNamespace

import pytest
from django.urls import reverse
from django.utils import timezone

from email_system.confidential import CREDENTIAL_TEMPLATE_TYPES
from email_system.models import EmailTemplate, EmailTemplateTranslation, ScheduledEmail
from tests.factories import EmailTemplateFactory
from tests.rbac.test_users_role_limits import _filled_in

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integrity,
    pytest.mark.usefixtures("no_background_work", "site_settings"),
]

XHR = {"HTTP_X_REQUESTED_WITH": "XMLHttpRequest"}
MJML = (
    "<mjml><mj-body><mj-section><mj-column><mj-text>{}</mj-text>"
    "</mj-column></mj-section></mj-body></mjml>"
)
CONTENT = {"subject": "Changed", "html_content": MJML.format("Changed"), "text_content": "Changed"}

# The types added to the owner's list lately, and the oldest two
OWNER_ONLY = [
    "password_reset",
    "order_confirmation",
    "pos_receipt",
    "pos_high_value_transaction",
    "newsletter_signup_confirm",
    "blog_subscription_confirmed",
    "license_maintenance_renewal",
    "digital_product_license_expired",
    "dev_license_approved",
    "booking_confirmation",
    "booking_reminder",
    "booking_rescheduled",
]


@pytest.fixture
def mail(monkeypatch):
    """Records test emails and translation jobs instead of making them."""
    sent, translated = [], []

    def send_template_email(**kwargs):
        sent.append(kwargs["template_type"])
        return SimpleNamespace(id="outbox-id")

    def translate_template(self, template, target_languages, **kwargs):
        translated.append((template.pk, target_languages))
        return {"success": True, "jobs": target_languages}

    monkeypatch.setattr(
        "email_system.services.email_sender.EmailSendingService.send_template_email",
        send_template_email,
    )
    monkeypatch.setattr(
        "email_system.services.translation_service."
        "EmailTemplateTranslationService.translate_template",
        translate_template,
    )
    return SimpleNamespace(sent=sent, translated=translated)


def _template(kind):
    return EmailTemplateFactory(
        template_type=kind,
        subject="Original",
        html_content=MJML.format(f"Body of the {kind}"),
        text_content=f"Body of the {kind}",
        is_active=False,
    )


def _url(name, template, *args):
    return reverse(f"email_system:{name}", args=[template.pk, *args])


def _in_recycle_bin(template):
    EmailTemplate.all_objects.filter(pk=template.pk).update(
        is_deleted=True, deleted_at=timezone.now()
    )


def _count(template):
    return EmailTemplate.objects.filter(template_type=template.template_type).count()


# name -> (prepare, request, whether it took effect given the count of the type before)
CHANGES = {
    "save": (
        None,
        lambda c, t: c.post(_url("template_edit", t), CONTENT, **XHR),
        lambda t, mail, before: EmailTemplate.objects.get(pk=t.pk).subject == "Changed",
    ),
    "clone": (
        None,
        lambda c, t: c.post(_url("clone_template", t)),
        lambda t, mail, before: _count(t) > before,
    ),
    "delete": (
        None,
        lambda c, t: c.post(_url("delete_template", t)),
        lambda t, mail, before: not EmailTemplate.objects.filter(pk=t.pk).exists(),
    ),
    "restore": (
        _in_recycle_bin,
        lambda c, t: c.post(_url("restore_template", t)),
        lambda t, mail, before: EmailTemplate.objects.filter(pk=t.pk).exists(),
    ),
    "toggle": (
        None,
        lambda c, t: c.post(_url("toggle_template_active", t)),
        lambda t, mail, before: EmailTemplate.objects.get(pk=t.pk).is_active,
    ),
    "translate": (
        None,
        lambda c, t: c.post(_url("translate_template", t), {"languages": ["fr"]}),
        lambda t, mail, before: mail.translated == [(t.pk, ["fr"])],
    ),
    "edit_translation": (
        None,
        lambda c, t: c.post(_url("edit_translation", t, "fr"), CONTENT, **XHR),
        lambda t, mail, before: EmailTemplateTranslation.objects.filter(
            template=t, language_code="fr", subject="Changed"
        ).exists(),
    ),
}


def _change(client, name, template, mail):
    prepare, send, took_effect = CHANGES[name]
    if prepare:
        prepare(template)
    before = _count(template)
    response = send(client, template)
    return took_effect(template, mail, before), response


@pytest.fixture
def email_staff(signed_in, staff_with_role):
    return signed_in(staff_with_role("mail-manager", {"email": "full"}))


# ---------------------------------------------------------------------------
# The template pages
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("name", CHANGES)
@pytest.mark.parametrize("kind", OWNER_ONLY)
def test_email_staff_cannot_change_a_credential_template(email_staff, mail, kind, name):
    template = _template(kind)

    worked, response = _change(email_staff, name, template, mail)

    assert not worked
    assert response.status_code == 403


@pytest.mark.parametrize("kind", sorted(CREDENTIAL_TEMPLATE_TYPES))
def test_no_credential_template_can_be_saved_by_email_staff(email_staff, mail, kind):
    worked, response = _change(email_staff, "save", _template(kind), mail)

    assert (worked, response.status_code) == (False, 403)


@pytest.mark.parametrize("name", CHANGES)
def test_the_owner_can_change_a_credential_template(signed_in, owner, mail, name):
    worked, response = _change(signed_in(owner), name, _template("password_reset"), mail)

    assert worked, f"HTTP {response.status_code}"


@pytest.mark.parametrize("name", CHANGES)
def test_email_staff_can_still_change_other_templates(email_staff, mail, name):
    worked, response = _change(email_staff, name, _template("order_shipped"), mail)

    assert worked, f"HTTP {response.status_code}"


READS = {
    "the editor": lambda c, t: c.get(_url("template_edit", t)),
    "the preview": lambda c, t: c.get(_url("template_preview", t)),
    "the rendered preview": lambda c, t: c.get(_url("template_preview_html", t)),
}


@pytest.mark.parametrize("read", READS)
@pytest.mark.parametrize("kind", ["password_reset", "pos_receipt", "booking_confirmation"])
def test_email_staff_can_look_at_a_credential_template(email_staff, kind, read):
    template = _template(kind)

    response = READS[read](email_staff, template)

    assert response.status_code == 200
    assert f"Body of the {kind}" in response.content.decode()


def test_email_staff_can_send_a_test_of_a_credential_template(email_staff, mail):
    """A test email uses sample data, so it stays open."""
    template = _template("password_reset")

    email_staff.post(_url("send_test_email", template), {"email": "me@staff.test.invalid"}, **XHR)

    assert mail.sent == ["password_reset"]


def test_translate_all_leaves_out_credential_templates_for_staff(email_staff, mail):
    kept = EmailTemplateFactory(template_type="order_shipped", is_system=True, language_code="en")
    EmailTemplateFactory(template_type="password_reset", is_system=True, language_code="en")

    email_staff.post(reverse("email_system:bulk_translate_all"))

    translated = {pk for pk, _languages in mail.translated}
    assert kept.pk in translated
    assert not EmailTemplate.objects.filter(
        pk__in=translated, template_type__in=CREDENTIAL_TEMPLATE_TYPES
    ).exists()


# ---------------------------------------------------------------------------
# The Django admin
# ---------------------------------------------------------------------------


def _admin(page, obj=None):
    args = [obj.pk] if obj is not None else []
    return reverse(f"admin:email_system_emailtemplate_{page}", args=args)


def _type_choices(client):
    form = client.get(_admin("add")).context["adminform"].form
    return {value for value, _label in form.fields["template_type"].choices}


def test_the_admin_offers_staff_no_credential_type_to_create(email_staff, signed_in, owner):
    staff_choices = _type_choices(email_staff)

    assert "order_shipped" in staff_choices
    assert not staff_choices & CREDENTIAL_TEMPLATE_TYPES
    assert "password_reset" in _type_choices(signed_in(owner))


def test_staff_cannot_create_a_credential_template_in_the_admin(email_staff, django_site):
    def add(kind):
        data = _filled_in(email_staff.get(_admin("add")), **CONTENT, template_type=kind)
        data["site"] = django_site.pk
        return email_staff.post(_admin("add"), data)

    def count(kind):
        return EmailTemplate.objects.filter(template_type=kind).count()

    shipped, reset = count("order_shipped"), count("password_reset")

    assert add("order_shipped").status_code == 302, "they may create another type"
    assert count("order_shipped") == shipped + 1

    assert add("password_reset").status_code == 200, "the form is shown again"
    assert count("password_reset") == reset


@pytest.mark.parametrize("kind", ["password_reset", "pos_receipt", "booking_confirmation"])
def test_staff_cannot_change_a_credential_template_in_the_admin(
    email_staff, signed_in, owner, kind
):
    template = _template(kind)
    data = _filled_in(signed_in(owner).get(_admin("change", template)), subject="Changed")

    assert email_staff.get(_admin("change", template)).status_code == 200, "they may look"
    response = email_staff.post(_admin("change", template), data)

    assert response.status_code == 403
    assert EmailTemplate.objects.get(pk=template.pk).subject == "Original"


def test_staff_cannot_turn_a_template_into_a_credential_one_in_the_admin(email_staff):
    template = _template("order_shipped")
    form = email_staff.get(_admin("change", template))

    saved = email_staff.post(_admin("change", template), _filled_in(form, subject="Changed"))
    assert saved.status_code == 302, "they may change the template itself"

    email_staff.post(_admin("change", template), _filled_in(form, template_type="password_reset"))
    assert EmailTemplate.objects.get(pk=template.pk).template_type == "order_shipped"


def test_the_owner_can_change_a_credential_template_in_the_admin(signed_in, owner):
    template = _template("password_reset")
    client = signed_in(owner)
    data = _filled_in(client.get(_admin("change", template)), subject="Changed")

    response = client.post(_admin("change", template), data)

    assert response.status_code == 302
    assert EmailTemplate.objects.get(pk=template.pk).subject == "Changed"


@pytest.mark.parametrize("action", ["activate_template", "clone_template"])
def test_admin_actions_leave_credential_templates_out_for_staff(email_staff, action):
    credential, other = _template("pos_receipt"), _template("order_shipped")
    counts = _count(credential), _count(other)

    email_staff.post(
        _admin("changelist"),
        {"action": action, "index": 0, "_selected_action": [credential.pk, other.pk]},
    )

    if action == "activate_template":
        assert not EmailTemplate.objects.get(pk=credential.pk).is_active
        assert EmailTemplate.objects.get(pk=other.pk).is_active
    else:
        assert (_count(credential), _count(other)) == (counts[0], counts[1] + 1)


def test_the_deactivate_action_leaves_credential_templates_out_for_staff(email_staff):
    credential, other = _template("pos_receipt"), _template("order_shipped")
    EmailTemplate.objects.filter(pk__in=[credential.pk, other.pk]).update(is_active=True)

    email_staff.post(
        _admin("changelist"),
        {
            "action": "deactivate_template",
            "index": 0,
            "_selected_action": [credential.pk, other.pk],
        },
    )

    assert EmailTemplate.objects.get(pk=credential.pk).is_active
    assert not EmailTemplate.objects.get(pk=other.pk).is_active


# ---------------------------------------------------------------------------
# Scheduled emails
# ---------------------------------------------------------------------------

LOCKED = ("template_type", "recipient_email", "context_json")


@pytest.fixture
def scheduled():
    return ScheduledEmail.objects.create(
        template_type="loyalty_points_expiring",
        recipient_email="jane@customer.test.invalid",
        context_json={"customer_name": "Jane"},
        scheduled_for=timezone.now() + timedelta(days=1),
    )


def _scheduled(page, obj=None):
    args = [obj.pk] if obj is not None else []
    return reverse(f"admin:email_system_scheduledemail_{page}", args=args)


def test_staff_see_who_and_what_of_a_scheduled_email_read_only(email_staff, scheduled):
    response = email_staff.get(_scheduled("change", scheduled))

    assert response.status_code == 200
    form = response.context["adminform"].form
    assert not set(LOCKED) & set(form.fields)
    html = response.content.decode()
    assert "jane@customer.test.invalid" in html and "loyalty_points_expiring" in html


def test_staff_cannot_readdress_or_refill_a_scheduled_email(
    email_staff, signed_in, owner, scheduled
):
    later = timezone.now() + timedelta(days=3)
    data = _filled_in(
        signed_in(owner).get(_scheduled("change", scheduled)),
        recipient_email="me@staff.test.invalid",
        template_type="password_reset",
        context_json='{"reset_url": "https://evil.example/"}',
    )
    data["scheduled_for_0"] = timezone.localtime(later).strftime("%Y-%m-%d")
    data["scheduled_for_1"] = timezone.localtime(later).strftime("%H:%M:%S")

    response = email_staff.post(_scheduled("change", scheduled), data)

    assert response.status_code == 302
    scheduled.refresh_from_db()
    assert scheduled.recipient_email == "jane@customer.test.invalid"
    assert scheduled.template_type == "loyalty_points_expiring"
    assert scheduled.context_json == {"customer_name": "Jane"}
    assert timezone.localtime(scheduled.scheduled_for).date() == timezone.localtime(later).date(), (
        "they may still move it"
    )


def test_staff_cannot_schedule_an_email(email_staff):
    assert email_staff.get(_scheduled("add")).status_code == 403
    response = email_staff.post(
        _scheduled("add"),
        {
            "template_type": "password_reset",
            "recipient_email": "me@staff.test.invalid",
            "context_json": "{}",
            "scheduled_for_0": "2030-01-01",
            "scheduled_for_1": "00:00:00",
            "status": "pending",
        },
    )
    assert response.status_code == 403
    assert not ScheduledEmail.objects.exists()


def test_the_owner_can_readdress_and_schedule(signed_in, owner, scheduled):
    client = signed_in(owner)

    form = client.get(_scheduled("change", scheduled)).context["adminform"].form
    assert set(LOCKED) <= set(form.fields)
    assert client.get(_scheduled("add")).status_code == 200

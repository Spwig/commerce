"""The owners' security notice is sent at once, and only the owner can delete it.

The notice that tells the owners how transactional email is sent has changed used to be
queued like any email, so staff could pause delivery or delete it from the outbox before
it went out. Now it is sent whatever the delivery mode, only the owner changes the
delivery mode, and only the owner deletes a confidential email or a security notice.
"""

import pytest
from django.urls import reverse

from core.models import SiteSettings
from email_system.models import EmailOutbox
from email_system.services.account_transport import email_owners
from tests.factories import EmailAccountFactory, EmailOutboxFactory
from tests.rbac.owner_mail import deliver
from tests.rbac.test_users_role_limits import _filled_in

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integrity,
    pytest.mark.usefixtures("no_background_work", "site_settings"),
]


@pytest.fixture
def account(site_settings):
    return EmailAccountFactory(default=True)


@pytest.fixture
def settings_staff(staff_with_role):
    return staff_with_role("settings-full", {"settings": "full"})


@pytest.fixture
def email_staff(staff_with_role):
    return staff_with_role("mail-full", {"email": "full"})


@pytest.mark.parametrize("mode", ["paused", "log_only"])
def test_the_owner_notice_is_sent_even_when_delivery_is_paused_or_logged(
    owner, account, site_settings, mode
):
    owner.email = "owner@shop.test.invalid"
    owner.save()
    site_settings.email_delivery_mode = mode
    site_settings.save()

    email_owners("Changed", "<p>Changed</p>", "Changed")

    notice = EmailOutbox.objects.get(to_email="owner@shop.test.invalid")
    assert notice.status == "queued"
    assert deliver(notice)["to"]


def test_settings_staff_cannot_change_the_delivery_mode(signed_in, settings_staff, site_settings):
    client = signed_in(settings_staff)
    url = reverse("admin:core_sitesettings_change", args=[site_settings.pk])
    page = client.get(url)
    assert "email_delivery_mode" not in page.context["adminform"].form.fields

    client.post(url, _filled_in(page, email_delivery_mode="paused", site_tagline="Changed"))

    site_settings = SiteSettings.objects.get(pk=site_settings.pk)
    assert site_settings.site_tagline == "Changed"
    assert site_settings.email_delivery_mode != "paused"


@pytest.mark.parametrize("template_type", ["password_reset", "security_notice"])
def test_email_staff_cannot_delete_a_confidential_email_from_the_outbox(
    signed_in, email_staff, account, template_type
):
    message = EmailOutboxFactory(account=account, template_type=template_type, status="queued")

    response = signed_in(email_staff).post(
        reverse("admin:email_system_emailoutbox_delete", args=[message.pk]), {"post": "yes"}
    )

    assert response.status_code == 403
    assert EmailOutbox.objects.filter(pk=message.pk).exists()


def test_the_owner_may_delete_an_email_from_the_outbox(signed_in, owner, account):
    message = EmailOutboxFactory(account=account, template_type="password_reset")

    signed_in(owner).post(
        reverse("admin:email_system_emailoutbox_delete", args=[message.pk]), {"post": "yes"}
    )

    assert not EmailOutbox.objects.filter(pk=message.pk).exists()

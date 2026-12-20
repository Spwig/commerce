"""Only the owner changes the web addresses every credential email links to.

Password reset, invitation and activation emails link to the store's address. Staff with
full Settings access could change it, and so send the owner's reset link to a host of
their own. Now only the owner may, in Site Settings and in the setup wizard; each change
is written to the audit log and the owners are told by email.
"""

import pytest
from django.urls import reverse

from admin_api.models import AdminAPIAuditLog
from email_system.models import EmailOutbox
from email_system.services.template_renderer import TemplateRenderer
from tests.factories import EmailAccountFactory
from tests.rbac.test_users_role_limits import _filled_in

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integrity,
    pytest.mark.usefixtures("no_background_work", "site_settings"),
]

OWN_HOST = "https://shop.test.invalid"
EVIL_HOST = "https://evil.test.invalid"


@pytest.fixture
def settings_staff(staff_with_role):
    return staff_with_role("settings-full", {"settings": "full"})


@pytest.fixture
def store(site_settings):
    site_settings.site_url = OWN_HOST
    site_settings.headless_storefront_url = ""
    site_settings.save()
    EmailAccountFactory(default=True)
    return site_settings


def _url(store):
    return reverse("admin:core_sitesettings_change", args=[store.pk])


def test_settings_staff_cannot_change_the_store_addresses(signed_in, settings_staff, store):
    client = signed_in(settings_staff)
    page = client.get(_url(store))
    fields = page.context["adminform"].form.fields
    assert "site_url" not in fields and "headless_storefront_url" not in fields

    response = client.post(
        _url(store),
        _filled_in(
            page, site_url=EVIL_HOST, headless_storefront_url=EVIL_HOST, site_tagline="Changed"
        ),
    )

    assert response.status_code == 302, "the rest of the form saves"
    store.refresh_from_db()
    assert store.site_tagline == "Changed"
    assert store.site_url == OWN_HOST
    assert store.headless_storefront_url == ""


def test_settings_staff_see_the_store_address_read_only(signed_in, settings_staff, store):
    html = signed_in(settings_staff).get(_url(store)).content.decode()

    assert OWN_HOST in html


def test_the_owner_changing_the_store_address_is_audited_and_told_to_the_owners(
    signed_in, owner, store, django_capture_on_commit_callbacks
):
    owner.email = "owner@shop.test.invalid"
    owner.save()
    client = signed_in(owner)
    page = client.get(_url(store))

    with django_capture_on_commit_callbacks(execute=True):
        response = client.post(_url(store), _filled_in(page, site_url="https://new.test.invalid"))

    assert response.status_code == 302
    store.refresh_from_db()
    assert store.site_url == "https://new.test.invalid"
    entry = AdminAPIAuditLog.objects.get(action="site_settings.address")
    assert entry.new_value == {"site_url": "https://new.test.invalid"}
    assert EmailOutbox.objects.filter(to_email="owner@shop.test.invalid").exists()


def test_an_unchanged_address_is_not_audited(
    signed_in, owner, store, django_capture_on_commit_callbacks
):
    client = signed_in(owner)
    page = client.get(_url(store))

    with django_capture_on_commit_callbacks(execute=True):
        client.post(_url(store), _filled_in(page, site_tagline="Other"))

    assert not AdminAPIAuditLog.objects.filter(action="site_settings.address").exists()


def _save_store_step(client, **data):
    url = reverse("setup_wizard:api_step_save", args=["store"])
    return client.post(url, {"site_name": "Shop", **data})


def test_settings_staff_cannot_set_the_address_in_the_setup_wizard(
    signed_in, settings_staff, store
):
    response = _save_store_step(signed_in(settings_staff), site_url=EVIL_HOST)

    assert response.status_code == 200, response.content
    store.refresh_from_db()
    assert store.site_url == OWN_HOST
    assert store.site_name == "Shop"


def test_the_owner_sets_the_address_in_the_setup_wizard(signed_in, owner, store):
    response = _save_store_step(signed_in(owner), site_url="https://new.test.invalid")

    assert response.status_code == 200, response.content
    store.refresh_from_db()
    assert store.site_url == "https://new.test.invalid"


def test_the_email_footer_escapes_the_store_address():
    html = TemplateRenderer()._inject_spwig_footer(
        "<body></body>", {"shop_url": 'https://x.test.invalid"><script>alert(1)</script>'}
    )

    assert "<script>" not in html
    assert "&lt;script&gt;" in html


def _save_field(client, field, value, pk=1):
    import json

    return client.post(
        reverse(
            "api_save_field_value",
            kwargs={"model_type": "core.sitesettings", "object_id": pk, "field_key": field},
        ),
        data=json.dumps({"value": value}),
        content_type="application/json",
    )


@pytest.mark.parametrize(
    "field", ["site_url", "headless_storefront_url", "email_test_redirect_address"]
)
def test_settings_staff_cannot_set_owner_only_fields_through_the_translation_api(
    signed_in, settings_staff, store, field
):
    response = _save_field(signed_in(settings_staff), field, "https://evil.test.invalid")

    store.refresh_from_db()
    assert response.status_code == 403
    assert store.site_url == OWN_HOST
    assert store.headless_storefront_url == ""
    assert store.email_test_redirect_address != "https://evil.test.invalid"


def test_the_translation_api_saves_only_declared_translatable_fields(
    signed_in, settings_staff, store
):
    refused = _save_field(signed_in(settings_staff), "admin_email", "x@evil.test.invalid")
    allowed = _save_field(signed_in(settings_staff), "site_tagline", "New tagline")

    store.refresh_from_db()
    assert refused.status_code == 400
    assert allowed.status_code == 200 and store.site_tagline == "New tagline"


def test_the_translation_api_refuses_a_value_that_fails_validation(
    signed_in, settings_staff, store
):
    too_long = _save_field(signed_in(settings_staff), "site_name", "x" * 5000)

    assert too_long.status_code == 400


def test_translations_of_owner_only_fields_are_refused_for_staff(signed_in, settings_staff, store):
    import json

    response = signed_in(settings_staff).post(
        reverse(
            "api_save_generic_translations",
            kwargs={"model_type": "core.sitesettings", "object_id": 1, "field_key": "site_url"},
        ),
        data=json.dumps({"translations": {"es": "https://evil.test.invalid"}}),
        content_type="application/json",
    )

    store.refresh_from_db()
    assert response.status_code == 403
    assert "evil" not in json.dumps(store.translations)

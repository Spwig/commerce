"""Connecting a payment provider in the admin, and changing the keys of an account."""

import json

import pytest
from django.contrib.admin.models import LogEntry
from django.urls import reverse

from payment_providers.models import PaymentProviderAccount
from payment_providers.services.account_setup import credential_form_fields, encrypt_for_account
from payment_providers.utils.encryption import decrypt_credentials, encrypt_credentials
from payment_providers.views import wizard
from tests.factories import ComponentRegistryFactory

pytestmark = pytest.mark.django_db

# As in the Stripe component: only the test keys are marked as required
SCHEMA = {
    "test_mode": {"type": "boolean", "label": "Test Mode", "required": True, "default": True},
    "test_secret_key": {"type": "password", "label": "Test Secret Key", "required": True},
    "test_webhook_secret": {"type": "password", "label": "Test Webhook Secret"},
    "live_publishable_key": {"type": "text", "label": "Live Publishable Key"},
    "live_secret_key": {"type": "password", "label": "Live Secret Key", "required": False},
    "live_webhook_secret": {"type": "password", "label": "Live Webhook Secret"},
    "descriptor": {"type": "text", "label": "Text on the bank statement"},
}
METHODS = {"_global": ["card", "grabpay"]}


class FakeProvider:
    tested_with = []

    def __init__(self, credentials=None, config=None):
        self.credentials = credentials

    def test_connection(self):
        self.tested_with.append(self.credentials)
        return {"success": True}

    def get_payment_method_types(self):
        return {"success": True, "methods": METHODS}


@pytest.fixture
def owner(client, django_user_model):
    user = django_user_model.objects.create_superuser("owner", "owner@example.com", "secret-pw-1")
    client.force_login(user, backend="django.contrib.auth.backends.ModelBackend")
    return client


@pytest.fixture
def component(tmp_path, monkeypatch):
    component = ComponentRegistryFactory(slug="acme_pay", component_type="payment_provider")
    folder = tmp_path / "payment_provider" / "acme_pay" / "current"
    folder.mkdir(parents=True)
    manifest = {
        "credential_schema": SCHEMA,
        "settings_schema": {"statement": {"type": "boolean", "label": "S", "default": True}},
    }
    (folder / "manifest.json").write_text(json.dumps(manifest))
    monkeypatch.setattr(wizard, "INTEGRATIONS_DIR", tmp_path)
    monkeypatch.setattr(
        "payment_providers.providers.registry.ProviderRegistry.get_provider",
        classmethod(lambda cls, slug: FakeProvider),
    )
    monkeypatch.setattr(FakeProvider, "tested_with", [])
    # These are live keys on a production store. A sandbox licence cached by an earlier test
    # in the same process would refuse them, and the wizard only warns when its sync fails.
    monkeypatch.setattr("core.license.LicenseManager.is_sandbox", lambda self: False)
    return component


@pytest.fixture
def account(component, owner, django_user_model):
    return PaymentProviderAccount.objects.create(
        component=component,
        user=django_user_model.objects.get(username="owner"),
        display_name="Acme",
        credentials_encrypted=encrypt_credentials(
            {
                "test_mode": False,
                "live_publishable_key": "pk_live_saved",
                "live_secret_key": "sk_live_saved",
                "descriptor": "MY SHOP",
            }
        ),
        settings={"statement": False, "from_support": "kept"},
        checkout_mode="integrated",
        is_active=False,
        sort_order=4,
        enabled_payment_methods={"_global": ["card"]},
    )


def _step(number):
    return reverse(f"payment_providers:wizard_step{number}")


def _send(client, step, data=None):
    """Send the form of a step, as the page that was opened last would."""
    setup = client.session[wizard.WizardSessionMixin.SESSION_KEY]["setup"]
    return client.post(_step(step), {"setup": setup, **(data or {})})


def _finish(client, **data):
    assert _send(client, 4).url == _step(4)
    return _send(client, 5, data)


def test_a_webhook_secret_is_added_to_an_existing_account(owner, account):
    change_page = reverse(
        "admin:payment_providers_paymentprovideraccount_change", args=[account.pk]
    )
    start = f"{_step(1)}?account={account.pk}"
    assert start in owner.get(change_page).content.decode()
    assert owner.get(start).url == _step(3)

    page = owner.get(_step(3)).content.decode()
    assert "MY SHOP" in page
    assert "pk_live_saved" not in page and "sk_live_saved" not in page

    response = _send(
        owner,
        3,
        {
            "live_webhook_secret": "whsec_new",
            "descriptor": "",
            "display_name": "Acme",
            "checkout_mode": "integrated",
        },
    )
    assert response.url == _step(4)
    assert "sk_live_saved" not in json.dumps(dict(owner.session))
    assert "whsec_new" not in owner.get(_step(3)).content.decode()

    # What the account has now is what the last page suggests
    _send(owner, 4)
    page = owner.get(_step(5))
    assert page.context["form"]["is_active"]["value"] is False
    assert page.context["settings_schema"]["statement"]["default"] is False

    _finish(owner, is_active="on", sort_order="4")
    saved = PaymentProviderAccount.objects.get()
    assert saved.pk == account.pk
    assert decrypt_credentials(saved.credentials_encrypted) == {
        "test_mode": False,
        "test_secret_key": "",
        "test_webhook_secret": "",
        "live_publishable_key": "pk_live_saved",
        "live_secret_key": "sk_live_saved",
        "live_webhook_secret": "whsec_new",
        "descriptor": "",
    }
    assert "sk_live_saved" not in json.dumps(saved.credentials_encrypted)
    assert FakeProvider.tested_with[-1]["live_secret_key"] == "sk_live_saved"
    assert saved.is_active and saved.connection_status == "connected"
    assert saved.settings == {"statement": False, "from_support": "kept"}
    assert saved.enabled_payment_methods == {"_global": ["card"]}

    # The history says who has changed what, but not the keys
    entry = LogEntry.objects.get(object_id=str(account.pk))
    assert entry.user.username == "owner"
    assert json.loads(entry.change_message) == [
        {"changed": {"fields": ["Live Webhook Secret", "Text on the bank statement"]}}
    ]


def test_an_account_can_be_connected_with_live_keys_only(owner, component):
    owner.post(_step(1), {"component_id": component.pk})
    form = {"display_name": "Acme", "checkout_mode": "hosted"}

    response = _send(owner, 3, form)
    assert [str(message) for message in response.context["messages"]] == [
        "Live Secret Key is required when in production mode."
    ]

    assert _send(owner, 3, {**form, "live_secret_key": "sk_live_x"}).url == _step(4)
    _finish(owner, is_active="on")
    account = PaymentProviderAccount.objects.get()
    assert account.test_mode is False
    assert account.enabled_payment_methods == METHODS


def test_keys_that_can_no_longer_be_read_have_to_be_entered_again(owner, account):
    account.credentials_encrypted["live_secret_key"] = {"encrypted": True, "value": "broken"}
    account.save()
    owner.get(f"{_step(1)}?account={account.pk}")
    fields = owner.get(_step(3)).context["credential_schema"]
    assert fields["live_secret_key"]["must_fill"]


def test_an_account_that_was_deleted_meanwhile_is_not_created_again(owner, account):
    owner.get(f"{_step(1)}?account={account.pk}")
    PaymentProviderAccount.objects.all().delete()
    changelist = reverse("admin:payment_providers_paymentprovideraccount_changelist")
    assert owner.get(_step(3)).url == changelist
    assert owner.get(f"{_step(1)}?account=not-an-account").url == changelist
    assert not PaymentProviderAccount.objects.exists()


def test_keys_typed_in_one_window_do_not_end_up_in_the_account_of_another(owner, account):
    other = PaymentProviderAccount.objects.get(pk=account.pk)
    other.pk, other.display_name = None, "Second account"
    other._state.adding = True
    other.save()

    owner.get(f"{_step(1)}?account={account.pk}")
    first_window = owner.session[wizard.WizardSessionMixin.SESSION_KEY]["setup"]
    owner.get(f"{_step(1)}?account={other.pk}")
    for step in (3, 4, 5):
        response = owner.post(
            _step(step),
            {
                "setup": first_window,
                "live_secret_key": "sk_live_first",
                "display_name": "Acme",
                "checkout_mode": "hosted",
            },
        )
        assert response.url == reverse("admin:payment_providers_paymentprovideraccount_changelist")
    for saved in PaymentProviderAccount.objects.all():
        assert decrypt_credentials(saved.credentials_encrypted)["live_secret_key"] == (
            "sk_live_saved"
        )


def test_choosing_a_provider_starts_a_new_account_without_old_keys(owner, account, component):
    owner.get(f"{_step(1)}?account={account.pk}")
    _send(owner, 3, {"live_secret_key": "x", "display_name": "Acme", "checkout_mode": "integrated"})
    _send(owner, 4)

    # A page to choose a provider was still open in another window
    owner.post(_step(1), {"component_id": component.pk})
    assert _send(owner, 5, {"is_active": "on"}).url == _step(3)
    fields = owner.get(_step(3)).context["credential_schema"]
    assert not any(field.get("is_saved") for field in fields.values())
    assert PaymentProviderAccount.objects.count() == 1


@pytest.mark.parametrize(
    ("name", "config"),
    [
        ("passphrase", {"type": "password"}),
        ("signature", {"type": "text", "secret": True}),
        ("api_key", {"type": "string"}),
        ("certificate", {"type": "textarea"}),
    ],
)
def test_secrets_of_any_provider_are_encrypted_and_not_shown(name, config):
    saved = encrypt_for_account({name: config}, {name: "very-secret"})
    assert "very-secret" not in json.dumps(saved)
    assert decrypt_credentials(saved) == {name: "very-secret"}
    field = credential_form_fields({name: config}, {name: "very-secret"})[name]
    assert field["is_saved"] and "saved_value" not in field

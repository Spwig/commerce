"""The keys of a payment account: entering them, and changing them later."""

from payment_providers.utils.encryption import encrypt_credentials, is_secret_field
from providers_common.utils import credential_environment, is_credential_needed

# Choices and switches are no secrets, whatever they are called
CHOICE_TYPES = ("boolean", "checkbox", "select", "multiselect", "number")


def is_secret(field_name, field_config):
    """Whether a value has to be encrypted, and may never be shown again."""
    field_type = field_config.get("type", "text")
    if field_config.get("secret") or field_type in ("password", "textarea"):
        return True
    return field_type not in CHOICE_TYPES and is_secret_field(field_name)


def encrypt_for_account(credential_schema, credentials):
    """Encrypt the secrets among the keys of a provider."""
    secret_fields = {name for name, config in credential_schema.items() if is_secret(name, config)}
    return encrypt_credentials(credentials, secret_fields)


def changed_fields(credential_schema, before, after):
    """Name the fields whose value has changed, without the values."""
    return [
        str(config.get("label") or config.get("title") or name)
        for name, config in credential_schema.items()
        if (before.get(name) or "") != (after.get(name) or "")
    ]


def credential_form_fields(credential_schema, saved):
    """Describe the fields of the credentials form, without the secrets saved before.

    Adds to each field of the manifest: ``saved_value`` for values that may be shown,
    ``is_saved`` for a secret that is kept if its field stays empty, ``needed`` when the field
    has to have a value, and ``must_fill`` when it has to be typed in now.
    """
    fields = {}
    for name, config in credential_schema.items():
        field = {**config, "environment": credential_environment(name)}
        if is_secret(name, config):
            field["is_saved"] = bool(saved.get(name))
        elif name in saved:
            field["saved_value"] = saved[name]
        field["needed"] = is_credential_needed(credential_schema, name)
        field["must_fill"] = field["needed"] and not field.get("is_saved")
        fields[name] = field
    return fields


def keep_saved_secrets(credential_schema, post_data, saved):
    """Return the submitted form with the saved secrets in place of the empty secret fields."""
    data = post_data.copy()
    for name, config in credential_schema.items():
        if is_secret(name, config) and saved.get(name) and not data.get(name, "").strip():
            data[name] = saved[name]
    return data

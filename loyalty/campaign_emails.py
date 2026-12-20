"""Which emails a loyalty campaign may send.

A campaign sends to every member it reaches, with values it fills in itself. It may send
loyalty notifications and marketing email, never an email that carries a sign-in link, an
invitation or a key (CREDENTIAL_TEMPLATE_TYPES): sent from a campaign, such an email would
look like the store's own and carry whatever link the campaign put in.
"""


def _defined_template_types():
    from email_system.models import EmailTemplate

    return EmailTemplate._meta.get_field("template_type").choices


def may_send_from_campaign(template_type) -> bool:
    """Whether a loyalty campaign may send emails of this template type.

    Only a defined email type: a made-up name that merely starts with ``loyalty_`` is
    not one.
    """
    from accounts.constants import MARKETING_EMAIL_TYPES
    from email_system.confidential import CREDENTIAL_TEMPLATE_TYPES
    from email_system.services.tracking_service import is_marketing_template_type

    if not template_type or template_type in CREDENTIAL_TEMPLATE_TYPES:
        return False
    if template_type not in {value for value, _label in _defined_template_types()}:
        return False
    return (
        template_type.startswith("loyalty_")
        or template_type in MARKETING_EMAIL_TYPES
        or is_marketing_template_type(template_type)
    )


def campaign_email_template_choices():
    """The template types a campaign may send, as (value, label) pairs for a picker."""
    return [
        (value, str(label))
        for value, label in _defined_template_types()
        if may_send_from_campaign(value)
    ]


def email_templates_in(config):
    """Every template a campaign's actions or journey steps would send, however nested."""
    found = []
    if isinstance(config, dict):
        if config.get("type") == "send_email":
            found.append(config.get("template"))
        for value in config.values():
            found += email_templates_in(value)
    elif isinstance(config, list):
        for item in config:
            found += email_templates_in(item)
    return found

"""Which emails may carry something that lets the reader act as the recipient."""

import re

# Messages that carry a sign-in link, an invitation, a key, a code or another link with a
# token. Their links are never counted, even where the type is marketing, and only the owner
# may change their templates. A link that only unsubscribes is not one of these: it is never
# counted, and staff see it with its token hidden.
CREDENTIAL_TEMPLATE_TYPES = frozenset(
    {
        # The notice to the owners that something security-relevant changed
        "security_notice",
        "password_reset",
        "email_verification",
        "verification_code",
        "staff_invitation",
        "account_invitation",
        "account_welcome",
        "membership_invitation",
        "gift_card_delivery",
        "digital_product_license_key",
        "digital_product_delivery",
        "order_confirmation",
        "license_purchase_confirmation",
        "license_trial_welcome",
        "hosted_provision_complete",
        # A key in the text
        "license_maintenance_renewal",
        "digital_product_license_expired",
        "dev_license_approved",
        # A link with a token: confirming a subscription (which records consent), or a receipt
        "newsletter_signup_confirm",
        "blog_subscription_confirmed",
        "pos_receipt",
        "pos_high_value_transaction",
        # A calendar link to the booking, by its id: every booking email sent with the
        # booking's details, the store's own copies included
        "booking_confirmation",
        "booking_reminder",
        "booking_rescheduled",
        "booking_pending_confirmation",
        "booking_cancelled",
        "booking_completed",
        "booking_no_show",
        "admin_new_booking",
        "admin_booking_cancelled",
    }
)


# Notices to the owners about a change that could hide a takeover. They are sent at once,
# whatever the delivery mode, and only the owner may delete them from the outbox.
SECURITY_NOTICE_TYPES = frozenset({"security_notice"})


# Messages that are known to carry no link, key or code that someone else could use. Staff
# other than the owner only see the text of these. A type added later stays confidential
# until someone has checked it.
BODY_VISIBLE_TEMPLATE_TYPES = frozenset(
    {
        "back_in_stock",
        "form_submission_admin_notification",
        "newsletter",
    }
)


def may_change_template(user, template_type):
    """Whether the user may change templates of this type.

    The emails of some types carry a sign-in link, an invitation or a key. Whoever can
    change their template can send that elsewhere, to themselves for one, and take over
    the account, the owner's included. Only the owner may change them.
    """
    return bool(user.is_superuser) or template_type not in CREDENTIAL_TEMPLATE_TYPES


def is_confidential_type(template_type):
    """Whether only the owner may read what emails of this type say."""
    return (template_type or "") not in BODY_VISIBLE_TEMPLATE_TYPES


def may_count_clicks(template_type):
    """Whether the links of an email may be wrapped to count clicks.

    A counted link is stored with its token, so only emails without secrets: the ones staff
    may read, and marketing emails, including every Campaign Studio type, which carry no
    sign-in link or key. Their unsubscribe and preference links are never counted.
    """
    from accounts.constants import MARKETING_EMAIL_TYPES
    from email_system.services.tracking_service import is_marketing_template_type

    template_type = template_type or ""
    if template_type in CREDENTIAL_TEMPLATE_TYPES:
        return False
    return (
        template_type in BODY_VISIBLE_TEMPLATE_TYPES
        or template_type in MARKETING_EMAIL_TYPES
        or is_marketing_template_type(template_type)
    )


# A link that acts for the recipient carries a token after one of these path segments:
# unsubscribing, managing preferences, confirming or verifying a subscription, accepting
# an invitation, downloading a purchase, opening a receipt
_TOKEN_LINK_RE = re.compile(
    r"(/(?:unsubscribe|preferences|confirm|verify|verify-email|accept|accept-invitation"
    r"|download|receipt)/)[^/\s\"'<>?#&]+",
    re.IGNORECASE,
)

# What a hidden token reads as
HIDDEN_TOKEN = "********"


def hide_link_tokens(text):
    """Return the text with the token of each link that acts for the recipient hidden.

    For staff other than the owner, who may read an email but not act as its recipient,
    for example unsubscribe them through the link in its footer.
    """
    return _TOKEN_LINK_RE.sub(rf"\1{HIDDEN_TOKEN}", text or "")

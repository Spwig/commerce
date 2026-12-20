"""Storefront newsletter signup — the anonymous marketing opt-in seam.

Two behaviours power the storefront newsletter forms (the page-builder element
and the footer/header widget both post here):

* ``subscribe_email`` — opt an email address into marketing from the storefront,
  honouring the merchant's double opt-in policy and recording consent evidence.
* ``confirm_subscription`` — complete a double opt-in from the emailed link, once
  the visitor presses the button on the page it opens (``confirmation_link_state``
  says what that page should offer).

Consent is deliberately conservative. When double opt-in is on (the default), a
new lead is created ``pending`` and only becomes emailable once it confirms.
When the email belongs to a registered customer, consent is mirrored into their
``CommunicationPreference`` — the authority that ``Subscriber.is_emailable``
defers to for linked users — so the two systems never disagree.
"""

import logging
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.sites.models import Site
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from django.utils import timezone

from core.client_ip import client_ip
from core.confirmation_tokens import (
    confirmation_token_issued_at,
    is_token_to_subscribe_again,
    new_confirmation_token,
)

from ..models import Subscriber
from . import suppression

logger = logging.getLogger("email_marketing")

# Opaque outcomes. Callers MUST NOT reveal these to anonymous visitors — doing so
# would let an attacker probe whether an address is already subscribed.
OUTCOME_CONFIRM_SENT = "confirm_sent"
OUTCOME_SUBSCRIBED = "subscribed"
OUTCOME_ALREADY = "already"

# What a confirmation link would do when opened: confirm a waiting subscription, or
# nothing, because it is confirmed already
LINK_CONFIRMS = "confirms"
LINK_CONFIRMED = "confirmed"

# Subscribers who asked to stop, or whose address stopped taking mail. A signup for one
# of them needs confirming whatever the merchant's policy, and changes nothing until then.
LEFT_STATUSES = (
    Subscriber.STATUS_UNSUBSCRIBED,
    Subscriber.STATUS_COMPLAINED,
    Subscriber.STATUS_BOUNCED,
)

# Subscribers whose record an anonymous signup must leave alone: those who left, and an
# active one not opted in (a customer's row a journey created, for one). A signup only
# stores a marked link; confirming it records their consent.
KEPT_STATUSES = (*LEFT_STATUSES, Subscriber.STATUS_ACTIVE)

# How long a confirmation link works. It is sent when the signup is recorded, at
# ``consent_timestamp``; a later signup sends a new one.
CONFIRMATION_LINK_MAX_AGE = timedelta(days=30)


def _client_ip(request):
    """The visitor's IP address for consent evidence (core.client_ip), or None.

    Never X-Forwarded-For, which the visitor writes: consent evidence must hold
    the address the signup really came from.
    """
    return client_ip(request)


def subscribe_email(email, *, request=None, source="signup", language=""):
    """Opt an email address into storefront marketing.

    Creates or refreshes a Subscriber for ``email``, recording consent metadata.
    When the merchant requires double opt-in the subscriber is left pending and a
    confirmation email is queued; otherwise it becomes active immediately.
    Returns an opaque outcome string (see the ``OUTCOME_*`` constants); callers
    must collapse it to a single response so subscription state cannot be probed.
    Raises ``django.core.exceptions.ValidationError`` on a malformed address.
    """
    email = (email or "").strip().lower()
    validate_email(email)

    site = Site.objects.get(pk=1)
    double_opt_in = Subscriber._double_opt_in_required()

    User = get_user_model()
    user = User.objects.filter(email__iexact=email, is_active=True).order_by("date_joined").first()
    # Linked only to an account that has confirmed the address: anyone can open an
    # account with any address
    owner = _account_that_owns(email) if user is not None else None

    ip = _client_ip(request)
    ua = request.META.get("HTTP_USER_AGENT", "")[:1000] if request is not None else ""

    with transaction.atomic():
        sub = Subscriber.objects.select_for_update().filter(site=site, email=email).first()
        # A registered customer's marketing consent must never be flipped by an
        # anonymous, unauthenticated POST without proof of inbox control. When the
        # address matches an account we therefore always require email confirmation,
        # even if the merchant has double opt-in switched off — the emailed token is
        # what authorises mirroring consent into their CommunicationPreference.
        # Someone who unsubscribed, complained or bounced is treated the same way: an
        # anonymous form can't undo that without a confirmed link. So is an active row
        # that isn't opted in: the form must not turn it pending or overwrite its record.
        kept = sub is not None and sub.status in KEPT_STATUSES
        require_confirm = double_opt_in or user is not None or kept

        already_emailable = (
            sub is not None
            and sub.status == Subscriber.STATUS_ACTIVE
            and sub.marketing_opt_in
            and (sub.marketing_verified or not double_opt_in)
        )
        if already_emailable:
            return OUTCOME_ALREADY

        if address_blocked(site, email, sub):
            # Nothing is sent to an address that complained, bounced or is blocked, and
            # nothing changes; the visitor gets the answer any other address would get
            return OUTCOME_CONFIRM_SENT if require_confirm else OUTCOME_SUBSCRIBED

        # Anti-bomb: a pending confirmation already stands. Don't rotate its token
        # (which would break the link in the first email) and don't re-send —
        # repeated submits of the same address must not spray confirmation mail.
        if sub is not None and require_confirm and _link_waits(sub):
            return OUTCOME_CONFIRM_SENT

        if kept:
            # Their status and the consent recorded for it stand until the link is
            # confirmed: only a new link is stored, which carries when it was issued
            sub.verification_token = new_confirmation_token(to_subscribe_again=True)
            sub.save(update_fields=["verification_token", "updated_at"])
            outcome = OUTCOME_CONFIRM_SENT
        else:
            if sub is None:
                sub = Subscriber(site=site, email=email, source=source)

            sub.user = owner or sub.user
            sub.marketing_opt_in = True
            sub.consent_source = "storefront_signup"
            sub.consent_ip = ip
            sub.consent_user_agent = ua
            sub.consent_timestamp = timezone.now()
            if language:
                sub.language_code = language

            if require_confirm:
                sub.status = Subscriber.STATUS_PENDING
                sub.marketing_verified = False
                sub.verification_token = new_confirmation_token()
                outcome = OUTCOME_CONFIRM_SENT
            else:
                sub.status = Subscriber.STATUS_ACTIVE
                sub.marketing_verified = True
                sub.verification_token = ""
                outcome = OUTCOME_SUBSCRIBED

            try:
                sub.save()
            except IntegrityError:
                # A concurrent signup (or a soft-deleted duplicate) collided on the
                # (site, email) uniqueness. Treat as already handled — non-enumerating.
                logger.info(
                    "Subscribe collision for a storefront signup; treating as already-subscribed"
                )
                return OUTCOME_ALREADY

    if outcome == OUTCOME_CONFIRM_SENT:
        _queue_confirmation(sub.pk)
    # Consent is only ever mirrored to a registered account from confirm_subscription
    # (i.e. after the emailed token is presented) — never from this anonymous path.

    return outcome


def address_blocked(site, email, sub=None):
    """Whether no confirmation email may go to this address.

    It is on the do-not-mail list, or its subscriber complained or bounced. Releasing the
    block doesn't change the subscriber; re-activating them stays a merchant's decision.
    """
    if sub is not None and sub.status in (
        Subscriber.STATUS_COMPLAINED,
        Subscriber.STATUS_BOUNCED,
    ):
        return True
    return suppression.is_suppressed(site, email)


def confirmation_link_state(token):
    """Say what a confirmation link would do, without doing it.

    ``LINK_CONFIRMS`` for a subscription waiting for this link, ``LINK_CONFIRMED`` when
    it is confirmed already, ``None`` for an unknown, expired or no longer usable link.
    Opening the link only shows this; a mail scanner that opens it confirms nothing.
    """
    if not token:
        return None
    sub = Subscriber.objects.filter(verification_token=token).exclude(verification_token="").first()
    return _link_state(sub)


def confirm_subscription(token, request=None):
    """Complete a double opt-in from an emailed confirmation link.

    A subscriber still waiting for confirmation is confirmed. Confirming again once they
    are active succeeds without changing anything. Unsubscribing and suppression clear
    the token, so the link of someone who has since left can never opt them back in;
    a new signup of theirs sends a new link, and its confirmation, made with
    ``request``, is recorded as their consent.
    Returns the Subscriber, else ``None``: for an unknown or expired link, for a
    subscriber who is neither waiting nor active, and for an address on the do-not-mail
    list.
    """
    if not token:
        return None

    with transaction.atomic():
        sub = (
            Subscriber.objects.select_for_update()
            .filter(verification_token=token)
            .exclude(verification_token="")
            .first()
        )
        state = _link_state(sub)
        if state is None:
            return None
        if state == LINK_CONFIRMED:
            return sub

        fields = ["status", "marketing_opt_in", "marketing_verified", "updated_at"]
        if sub.status in KEPT_STATUSES:
            # Consent is given now, by this confirmation: the signup left the record as it was
            sub.consent_source = "storefront_signup"
            sub.consent_ip = _client_ip(request)
            sub.consent_user_agent = (
                request.META.get("HTTP_USER_AGENT", "")[:1000] if request is not None else ""
            )
            sub.consent_timestamp = timezone.now()
            fields += ["consent_source", "consent_ip", "consent_user_agent", "consent_timestamp"]
        if sub.user_id is None:
            # A customer who has confirmed this address gets the consent mirrored to their
            # account too; an account that merely uses the address does not
            owner = _account_that_owns(sub.email)
            if owner is not None:
                sub.user = owner
                fields.append("user")
        sub.status = Subscriber.STATUS_ACTIVE
        sub.marketing_opt_in = True
        sub.marketing_verified = True
        sub.save(update_fields=fields)

    if sub.user_id:
        _mirror_optin_to_preferences(sub.user, verified=True)

    return sub


def _account_that_owns(email):
    """The active customer account that has confirmed this email address, if any."""
    from accounts.services.email_ownership import owns_email

    accounts = get_user_model().objects.filter(email__iexact=email, is_active=True)
    return next((user for user in accounts.order_by("date_joined") if owns_email(user)), None)


def _link_state(sub):
    """What the confirmation link of ``sub`` would do (see ``confirmation_link_state``)."""
    if sub is None:
        return None
    # Blocked: on the do-not-mail list (also when the block left the subscriber as it was),
    # or complained or bounced, also after the link was sent. The link must not lift that.
    if address_blocked(sub.site_id, sub.email, sub):
        return None
    if sub.status == Subscriber.STATUS_ACTIVE:
        if sub.marketing_opt_in and sub.marketing_verified:
            return LINK_CONFIRMED
        # An active row that isn't opted in may have a link to subscribe waiting; an
        # expired or unmarked one confirms nothing, and must not say it did
        return LINK_CONFIRMS if _link_waits(sub) else None
    return LINK_CONFIRMS if _link_waits(sub) else None


def _link_waits(sub):
    """Whether the subscriber has a usable link waiting to be confirmed."""
    if not sub.verification_token or _confirmation_expired(sub):
        return False
    if sub.status == Subscriber.STATUS_PENDING:
        return True
    # Someone who left, or an active row not opted in, has a link only from a signup since,
    # marked as such; a link from before they left (staff may have changed the status) is
    # not one of those
    return sub.status in KEPT_STATUSES and is_token_to_subscribe_again(sub.verification_token)


def _confirmation_expired(sub):
    """Whether the confirmation link of a subscriber is too old to use.

    A pending signup's link was sent when the signup was recorded. Someone who left keeps
    the consent recorded earlier until they confirm, so their link says when it was issued.
    """
    if sub.status == Subscriber.STATUS_PENDING:
        sent_at = sub.consent_timestamp
    else:
        sent_at = confirmation_token_issued_at(sub.verification_token)
    return sent_at is None or sent_at < timezone.now() - CONFIRMATION_LINK_MAX_AGE


def _queue_confirmation(subscriber_id):
    """Queue the double opt-in confirmation email (inline fallback if no broker)."""
    from ..tasks import send_subscription_confirmation

    try:
        send_subscription_confirmation.delay(str(subscriber_id))
    except Exception as exc:  # noqa: BLE001 — broker down (e.g. local dev): send inline
        logger.warning("Confirmation email broker unavailable, sending inline: %s", exc)
        try:
            send_subscription_confirmation(str(subscriber_id))
        except Exception:  # noqa: BLE001 — best effort; a failed email must not 500 the signup
            logger.exception("Inline confirmation email failed for subscriber %s", subscriber_id)


def _mirror_optin_to_preferences(user, *, verified):
    """Mirror marketing consent into the linked customer's CommunicationPreference.

    ``Subscriber.is_emailable`` defers to CommunicationPreference for registered
    users, so a storefront opt-in that didn't update it would never actually be
    emailable. Only marketing consent is mirrored: a customer who turned email off
    altogether keeps it off. Best-effort: a failure here must not break the signup.
    """
    try:
        from accounts.models import CommunicationPreference
        from accounts.services.email_ownership import owns_email
        from accounts.services.preference_audit_service import PreferenceAuditService
        from accounts.services.preference_service import PreferenceService

        if not owns_email(user):
            # Confirming the link proves the address, not that this account owns it
            logger.info("Opt-in not mirrored to an account that hasn't confirmed its email")
            return

        prefs, _ = CommunicationPreference.get_or_create_for_user(user)
        changed = []
        # Track flips of the audit-reconstructed fields so the storefront
        # double opt-in writes a PreferenceChangeLog, like every other
        # mutation path. Without it, _opt_in_counts_as_of() would seed from the
        # post-confirmation True value with no event to rewind and count the
        # user as opted-in for cutoffs predating the actual consent (GDPR proof
        # gap + inflated historical reports).
        audit_changes = {}
        if not prefs.email_marketing:
            prefs.email_marketing = True
            changed.append("email_marketing")
            audit_changes["email_marketing"] = {"old": False, "new": True}
        if verified and not prefs.email_verified:
            prefs.email_verified = True
            prefs.email_verified_at = timezone.now()
            changed += ["email_verified", "email_verified_at"]
            audit_changes["email_verified"] = {"old": False, "new": True}
        if changed:
            prefs.save(update_fields=changed)
            if audit_changes:
                PreferenceAuditService.log_bulk_update(
                    preference=prefs,
                    changes=audit_changes,
                    source="user",
                )
            try:
                PreferenceService.invalidate_cache(user.id)
            except Exception:  # noqa: BLE001 — cache layer is optional
                pass
    except Exception as exc:  # noqa: BLE001 — best-effort mirror
        logger.warning("Could not mirror storefront opt-in to preferences: %s", exc)

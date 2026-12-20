"""
Core Signals

Signal handlers for core functionality including:
- Sign-in revocation on password change, and 2FA trusted device management
- Maintenance mode cache invalidation
- Help topic semantic search indexing
"""

import logging

from django.db.models.signals import post_delete, post_save, pre_save
from django.utils import timezone

logger = logging.getLogger(__name__)


# =============================================================================
# MAINTENANCE MODE CACHE INVALIDATION
# =============================================================================


def warn_on_currency_change(sender, instance, **kwargs):
    """
    Log a warning when SiteSettings.default_currency is changed.
    Existing records retain their original currency — the merchant may need
    to run: manage.py fix_currency_defaults --from-currency X --to-currency Y
    """
    if not instance.pk:
        return
    try:
        old = sender.objects.get(pk=instance.pk)
        if old.default_currency != instance.default_currency:
            logger.warning(
                "Default currency changed from %s to %s. Existing records "
                "retain their original currency. To bulk-update, run: "
                "manage.py fix_currency_defaults --from-currency %s --to-currency %s",
                old.default_currency,
                instance.default_currency,
                old.default_currency,
                instance.default_currency,
            )
    except sender.DoesNotExist:
        pass


def invalidate_maintenance_cache_on_save(sender, instance, **kwargs):
    """
    Invalidate maintenance mode cache when SiteSettings is saved.

    This ensures that changes to maintenance_mode take effect immediately
    rather than waiting for the cache to expire.
    """
    from core.middleware.maintenance import invalidate_maintenance_cache

    try:
        invalidate_maintenance_cache()
        logger.debug("Maintenance mode cache invalidated after SiteSettings save")
    except Exception as e:
        logger.error(f"Error invalidating maintenance cache: {e}")


# Set by note_password_change (pre_save), read by revoke_sign_ins_on_password_change.
_PASSWORD_CHANGED_ATTR = "_spwig_password_changed_in_this_save"
# The hash of a password set with set_password() that a save has not written yet.
_PASSWORD_PENDING_ATTR = "_spwig_password_set_not_saved"


def note_password_change(sender, instance, raw=False, update_fields=None, **kwargs):
    """
    Note, before a user is saved, whether the save changes or turns off their password.

    A change is real when ``set_password()`` left the new password in ``_password``
    (Django clears it after the save, and nothing else sets it). A hasher upgrade at
    sign-in rehashes the same password with ``_password`` cleared, so it does not
    count; comparing hashes would count every rehash. Turning password sign-in off
    (``set_unusable_password()``: the admin's "Disable password-based
    authentication", anonymising an account) sets no ``_password``, so it is told by
    the stored password going from usable to unusable. That needs one lookup, and
    only for a save that writes an unusable password to an existing account.

    Django clears ``_password`` after every save, even one whose ``update_fields``
    leave the password out. So a password set and then saved that way is remembered
    here (by its hash) until a later save writes it, and that save counts as the
    change, unless the instance was reloaded in between and holds the old hash again.
    """
    from django.contrib.auth import get_user_model
    from django.contrib.auth.hashers import is_password_usable

    if sender != get_user_model():
        return
    changed = False
    if not raw and not instance._state.adding and instance.pk is not None:
        new_password = getattr(instance, "_password", None) is not None
        if update_fields is None or "password" in update_fields:
            pending = getattr(instance, _PASSWORD_PENDING_ATTR, None)
            if new_password or (pending is not None and pending == instance.password):
                changed = True
            elif not instance.has_usable_password():
                stored = (
                    sender.objects.filter(pk=instance.pk).values_list("password", flat=True).first()
                )
                changed = stored is not None and is_password_usable(stored)
            setattr(instance, _PASSWORD_PENDING_ATTR, None)
        elif new_password:
            setattr(instance, _PASSWORD_PENDING_ATTR, instance.password)
    setattr(instance, _PASSWORD_CHANGED_ATTR, changed)


def revoke_sign_ins_on_password_change(sender, instance, **kwargs):
    """
    End the account's tokens, app and till sign-ins and trusted devices when its password changes.

    Runs after any save that ``note_password_change`` found changing or turning off
    the password. The revocation runs in the same transaction as the save, so it
    never outlives a rolled-back change.
    """
    from django.contrib.auth import get_user_model

    if sender != get_user_model():
        return
    if not getattr(instance, _PASSWORD_CHANGED_ATTR, False):
        return
    setattr(instance, _PASSWORD_CHANGED_ATTR, False)

    from core.services.password_change import revoke_sign_ins_after_password_change

    revoke_sign_ins_after_password_change(instance)


def revoke_trusted_devices_on_mfa_removed(sender, request, user, authenticator, **kwargs):
    """
    Revoke all trusted devices when MFA is disabled.

    When a user disables 2FA, their trusted devices should no longer
    bypass 2FA verification.
    """
    try:
        from core.models import TrustedDevice

        count = TrustedDevice.revoke_all_for_user(user, reason="2FA deactivated")
        if count:
            logger.info(
                f"Revoked {count} trusted device(s) for user {user.email} due to MFA removal"
            )
    except Exception as e:
        logger.error(f"Error revoking trusted devices on MFA removal: {e}")


def mark_session_verified_on_mfa_added(sender, request=None, user=None, **kwargs):
    """
    Count the session that turns 2FA on as having finished 2FA.

    Setting 2FA up means entering a code from the new authenticator, which
    proves the user holds it. Without this, MFASessionGateMiddleware would sign
    them out of the very session they used to set 2FA up.
    """
    if request is None or user is None or not hasattr(request, "session"):
        return
    if getattr(getattr(request, "user", None), "pk", None) != user.pk:
        return
    from core.services.mfa_session import complete_session_mfa

    complete_session_mfa(request)


def revoke_api_tokens_on_mfa_added(sender, instance, created, **kwargs):
    """
    Revoke the account's API tokens when it gets a TOTP app or security key.

    Tokens issued until now needed only the password, and refresh tokens can be renewed
    indefinitely. The account signs in again with a code, the till included.
    """
    if not created:
        return
    from core.services.mfa_session import code_authenticator_types

    if instance.type not in code_authenticator_types():
        return
    from rest_framework.authtoken.models import Token

    from admin_api.models import MobileAuthToken

    Token.objects.filter(user_id=instance.user_id).delete()
    MobileAuthToken.objects.filter(user_id=instance.user_id, is_revoked=False).update(
        is_revoked=True, revoked_at=timezone.now(), revoked_reason="2FA turned on"
    )


# =============================================================================
# DOMAIN SYNC ON SITE_URL CHANGE
# =============================================================================


def sync_domain_on_site_url_change(sender, instance, **kwargs):
    """
    When SiteSettings.site_url changes, sync the domain to
    DomainConfiguration.domain and Site.domain so all three stores
    stay consistent. SiteSettings.site_url is the master.
    """
    try:
        from urllib.parse import urlparse

        parsed = urlparse(instance.site_url)
        domain = parsed.hostname or ""
    except Exception:
        return

    if not domain or domain in ("example.com", "localhost", "127.0.0.1"):
        return

    # Check if this is actually a change by comparing to the current value
    update_fields = kwargs.get("update_fields")

    # If update_fields is specified and site_url isn't in it, skip
    if update_fields is not None and "site_url" not in update_fields:
        return

    # Sync to DomainConfiguration.domain (create row if it doesn't exist yet)
    try:
        from domain_ssl.models import DomainConfiguration

        config, _ = DomainConfiguration.objects.get_or_create(pk=1)
        if config.domain != domain:
            config.domain = domain
            config.save(update_fields=["domain", "updated_at"])
            logger.info("Synced DomainConfiguration.domain to %s", domain)
    except Exception as e:
        logger.debug("Could not sync DomainConfiguration.domain: %s", e)

    # Sync to Site.domain (django.contrib.sites)
    try:
        from django.contrib.sites.models import Site

        site = Site.objects.filter(pk=1).first()
        if site and site.domain != domain:
            site.domain = domain
            site.save(update_fields=["domain"])
            logger.info("Synced Site.domain to %s", domain)
    except Exception as e:
        logger.debug("Could not sync Site.domain: %s", e)


# =============================================================================
# HELP TOPIC SEMANTIC SEARCH INDEXING
# =============================================================================


def reindex_help_topic_on_save(sender, instance, created, **kwargs):
    """
    Trigger async reindex when a help topic is saved.

    Only triggers for published topics to avoid indexing drafts.
    Uses cache-based deduplication to prevent flooding the task queue
    when bulk operations (e.g. sync_help) save many topics at once,
    or when containers restart and re-run startup commands.
    """
    # Allow callers to suppress reindexing (e.g. bulk sync operations)
    if getattr(instance, "_skip_reindex", False):
        return

    if instance.is_published:
        try:
            from django.core.cache import cache

            from core.tasks import index_help_topic_async

            # Dedup: skip if a reindex task was already queued recently
            cache_key = f"help_reindex_queued:{instance.id}"
            if cache.get(cache_key):
                logger.debug(f"Skipping duplicate reindex for help topic: {instance.slug}")
                return

            index_help_topic_async.delay(instance.id)
            # 10 minute dedup window - long enough to cover bulk syncs
            # and container restarts, short enough for legitimate re-indexes
            cache.set(cache_key, True, timeout=600)
            logger.debug(f"Queued async reindex for help topic: {instance.slug}")
        except Exception as e:
            logger.error(f"Error queuing help topic reindex: {e}")


def cleanup_help_index_on_delete(sender, instance, **kwargs):
    """
    Log when help index is deleted (CASCADE handles cleanup automatically).
    """
    logger.info(f"Search index for help topic {instance.slug} will be deleted via CASCADE")


def connect_signals():
    """
    Connect all signal handlers.

    This should be called from core.apps.CoreConfig.ready()
    """
    from django.contrib.auth import get_user_model

    User = get_user_model()

    # A real password change, or turning password sign-in off, ends tokens,
    # app/till sign-ins and trusted devices
    pre_save.connect(
        note_password_change,
        sender=User,
        dispatch_uid="core_note_password_change",
    )
    post_save.connect(
        revoke_sign_ins_on_password_change,
        sender=User,
        dispatch_uid="core_revoke_sign_ins_on_password_change",
    )

    # Connect MFA removed signal (from django-allauth)
    try:
        from allauth.mfa.signals import authenticator_removed

        authenticator_removed.connect(
            revoke_trusted_devices_on_mfa_removed,
            dispatch_uid="core_revoke_trusted_devices_on_mfa_removed",
        )
        logger.debug("Connected MFA removal signal handler")
    except ImportError:
        logger.warning("allauth.mfa.signals not available, MFA removal handler not connected")

    # 2FA turned on: the setting-up session counts as verified, and any API
    # token issued for the password alone is revoked.
    from allauth.mfa.models import Authenticator
    from allauth.mfa.signals import authenticator_added

    authenticator_added.connect(
        mark_session_verified_on_mfa_added,
        dispatch_uid="core_mark_session_verified_on_mfa_added",
    )
    post_save.connect(
        revoke_api_tokens_on_mfa_added,
        sender=Authenticator,
        dispatch_uid="core_revoke_api_tokens_on_mfa_added",
    )

    # Connect maintenance cache invalidation signal
    from core.models import SiteSettings

    post_save.connect(
        invalidate_maintenance_cache_on_save,
        sender=SiteSettings,
        dispatch_uid="core_invalidate_maintenance_cache_on_save",
    )
    logger.debug("Connected maintenance cache invalidation signal handler")

    # Connect currency change warning signal
    pre_save.connect(
        warn_on_currency_change, sender=SiteSettings, dispatch_uid="core_warn_on_currency_change"
    )

    # Connect domain sync signal (site_url → DomainConfiguration + Site)
    post_save.connect(
        sync_domain_on_site_url_change,
        sender=SiteSettings,
        dispatch_uid="core_sync_domain_on_site_url_change",
    )
    logger.debug("Connected domain sync signal handler")

    # Connect help topic indexing signals
    from core.models import HelpTopic

    post_save.connect(
        reindex_help_topic_on_save, sender=HelpTopic, dispatch_uid="core_reindex_help_topic_on_save"
    )
    post_delete.connect(
        cleanup_help_index_on_delete,
        sender=HelpTopic,
        dispatch_uid="core_cleanup_help_index_on_delete",
    )
    logger.debug("Connected help topic semantic search signal handlers")

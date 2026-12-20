"""
Account Creation Service
Handles account creation at different checkout timing points with transaction safety
"""

import logging
import uuid
from typing import Any, Optional

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils.translation import gettext_lazy as _

from .email_matching import same_email
from .guest_accounts import available_username, can_sign_in, guest_accounts, is_guest_account

User = get_user_model()
logger = logging.getLogger(__name__)


class AccountCreationService:
    """Service for creating user accounts during checkout flow"""

    @staticmethod
    def _normalize_email(email: str) -> str:
        """Normalize email for consistent lookup: lowercase + strip whitespace"""
        return email.lower().strip() if email else ""

    @staticmethod
    def create_guest_user(email: str, first_name: str = "", last_name: str = "") -> User:
        """
        Get or create a guest user account by normalized email.

        If a guest user with the same email already exists, reuses that user
        (updating name fields if provided). This ensures all guest orders for
        the same email accumulate on one User record.

        Only a real guest is reused: a guest_ username and no password. An
        account someone can sign in to never receives a guest's orders, even
        if its username starts with guest_.

        Args:
            email: Customer email
            first_name: Customer first name (optional)
            last_name: Customer last name (optional)

        Returns:
            User instance with unusable password
        """
        normalized_email = AccountCreationService._normalize_email(email)

        # Look for existing guest user with this email
        # The database's case-insensitive match also pairs look-alikes ("ı"/"i",
        # "ſ"/"s"), so each candidate is checked again before its orders are shared.
        existing_guest = next(
            (
                guest
                for guest in guest_accounts(
                    User.objects.filter(email__iexact=normalized_email)
                ).order_by("-date_joined")
                if same_email(guest.email, normalized_email)
            ),
            None,
        )

        if existing_guest:
            # Update name if provided and currently empty
            updated = False
            if first_name and not existing_guest.first_name:
                existing_guest.first_name = first_name
                updated = True
            if last_name and not existing_guest.last_name:
                existing_guest.last_name = last_name
                updated = True
            if updated:
                existing_guest.save(update_fields=["first_name", "last_name"])

            logger.info(
                f"Reused existing guest user: {existing_guest.username} ({normalized_email})"
            )
            return existing_guest

        # No existing guest — create new one
        username = f"guest_{uuid.uuid4().hex[:12]}"

        user = User.objects.create_user(
            username=username,
            email=normalized_email,
            first_name=first_name,
            last_name=last_name,
        )

        # Set unusable password (guest accounts can't login)
        user.set_unusable_password()
        user.save()

        logger.info(f"Created guest user: {user.username} ({normalized_email})")
        return user

    @staticmethod
    def account_for_purchase(email: str, name: str = "", signed_in_user=None) -> User:
        """
        Pick the account a purchase made with this email belongs to.

        The signed-in customer's own account first. Otherwise an account someone can
        sign in to that has confirmed this email, and failing that the email's checkout
        guest, made if needed. An account that never confirmed the address is never
        used: anyone can register any email, and a purchase must not go to a stranger.

        Args:
            email: Email the buyer gave
            name: Buyer's full name, used for a new guest
            signed_in_user: request.user, if any
        """
        from .email_ownership import owns_email

        if signed_in_user is not None and signed_in_user.is_authenticated:
            return signed_in_user

        normalized_email = AccountCreationService._normalize_email(email)
        for user in User.objects.filter(email__iexact=normalized_email).order_by("pk"):
            if can_sign_in(user) and owns_email(user):
                return user

        name_parts = (name or "").split(" ", 1)
        return AccountCreationService.create_guest_user(
            email=normalized_email,
            first_name=name_parts[0],
            last_name=name_parts[1] if len(name_parts) > 1 else "",
        )

    @staticmethod
    @transaction.atomic
    def convert_guest_to_full_account(
        user: User, password: str, send_confirmation_email: bool = True
    ) -> tuple[bool, str]:
        """
        Convert guest user to full account with password

        Only for a real guest (guest_ username, no password), and only from a page
        reached through a link sent to the guest's email: the other guests with the
        same email are merged in, so the caller must have proved the inbox is theirs.

        Args:
            user: Guest User instance
            password: New password
            send_confirmation_email: Send email verification

        Returns:
            Tuple of (success: bool, message: str)
        """
        # An account with a password is not a guest, whatever its username says.
        if not is_guest_account(user):
            return False, _("User is not a guest account")

        try:
            # Merge any other guest users with the same email first
            # This ensures all historical orders end up on this account
            if user.email:
                other_guests = list(
                    guest_accounts(User.objects.filter(email__iexact=user.email)).exclude(
                        pk=user.pk
                    )
                )
                if other_guests:
                    merge_stats = AccountCreationService.merge_guest_users(user, other_guests)
                    logger.info(f"Pre-conversion merge for {user.email}: {merge_stats}")

            # Use full email as username, never a guest_ one, numbered if another
            # account already has it
            user.username = available_username(user.email.lower(), exclude_pk=user.pk)
            user.set_password(password)
            user.save()

            # Send email verification if enabled
            if send_confirmation_email:
                try:
                    from allauth.account.models import EmailAddress

                    # Create/update email address record
                    email_address, created = EmailAddress.objects.get_or_create(
                        user=user, email=user.email, defaults={"primary": True, "verified": False}
                    )

                    if not email_address.verified:
                        # No browser request here: allauth builds the link from
                        # Site 1 and ACCOUNT_DEFAULT_HTTP_PROTOCOL.
                        email_address.send_confirmation(request=None)
                except Exception as e:
                    logger.warning(f"Failed to send confirmation email: {e}")
                    # Don't fail the whole operation if email fails

            logger.info(f"Converted guest user to full account: {user.username}")
            return True, _("Account created successfully!")

        except Exception as e:
            logger.error(f"Failed to convert guest to full account: {e}")
            return False, _("Failed to create account. Please try again.")

    @staticmethod
    @transaction.atomic
    def create_account_during_checkout(
        email: str,
        password: str,
        first_name: str = "",
        last_name: str = "",
        send_confirmation: bool = True,
    ) -> tuple[bool, str, User | None]:
        """
        Create full account during checkout (timing: during_checkout or before_checkout)

        Args:
            email: Customer email
            password: Account password
            first_name: Customer first name
            last_name: Customer last name
            send_confirmation: Send verification email

        Returns:
            Tuple of (success: bool, message: str, user: User or None)
        """
        # Check if a registered (non-guest) account already exists with this email.
        # Only a real guest is left out: a guest_ account someone can sign in to counts.
        normalized_email = AccountCreationService._normalize_email(email)
        if (
            User.objects.filter(email__iexact=normalized_email)
            .exclude(pk__in=guest_accounts().values("pk"))
            .exists()
        ):
            return False, _("An account with this email already exists"), None

        try:
            # Always a new user. Nobody has proved here that the email is theirs, so an
            # earlier guest's orders and addresses must not come with the account. A
            # link sent to that email turns the guest itself into an account.
            #
            # Generate username from email, never one the store keeps for guests,
            # numbered if another account already has it
            username = available_username(email.split("@")[0] if email else "user")

            # Create user
            user = User.objects.create_user(
                username=username,
                email=normalized_email,
                password=password,
                first_name=first_name,
                last_name=last_name,
            )

            # Setup email verification
            if send_confirmation:
                try:
                    from allauth.account.models import EmailAddress

                    email_address = EmailAddress.objects.create(
                        user=user, email=user.email, primary=True, verified=False
                    )

                    # No browser request here: allauth builds the link from
                    # Site 1 and ACCOUNT_DEFAULT_HTTP_PROTOCOL.
                    email_address.send_confirmation(request=None)
                except Exception as e:
                    logger.warning(f"Failed to send confirmation email: {e}")
                    # Don't fail account creation if email fails

            logger.info(f"Created account during checkout: {username}")
            return True, _("Account created successfully!"), user

        except Exception as e:
            logger.error(f"Failed to create account during checkout: {e}")
            return False, _("Failed to create account. Please try again."), None

    @staticmethod
    @transaction.atomic
    def merge_guest_users(canonical_user: "User", duplicate_users: list) -> dict[str, Any]:
        """
        Merge duplicate guest users into a single canonical user.

        Reassigns all orders, addresses, and related records from duplicate
        users to the canonical user, then deletes the duplicates. A duplicate
        that has a password is not a guest and is left alone.

        Args:
            canonical_user: The guest User to keep (all records merge into this)
            duplicate_users: List of duplicate guest Users to merge and delete

        Returns:
            Dict with merge statistics: orders_moved, addresses_moved, users_deleted
        """
        from orders.models import Address, Order

        stats = {"orders_moved": 0, "addresses_moved": 0, "users_deleted": 0}

        for dup_user in duplicate_users:
            if dup_user.pk == canonical_user.pk:
                continue
            if not is_guest_account(dup_user):
                logger.warning(
                    f"Not merging {dup_user.username} (pk={dup_user.pk}): "
                    "it is not a guest account (guest_ username, no password)"
                )
                continue

            # Reassign orders
            orders_moved = Order.objects.filter(user=dup_user).update(user=canonical_user)
            stats["orders_moved"] += orders_moved

            # Reassign addresses. QuerySet.update() bypasses Address.save(),
            # so its logic that clears the previous default never runs. Clear
            # the duplicate's default flags for any address type where the
            # canonical user already has an active default, to avoid leaving
            # the canonical user with multiple active defaults of the same type.
            existing_default_types = set(
                Address.objects.filter(
                    user=canonical_user, is_default=True, is_active=True
                ).values_list("address_type", flat=True)
            )
            if existing_default_types:
                Address.objects.filter(
                    user=dup_user,
                    is_default=True,
                    is_active=True,
                    address_type__in=existing_default_types,
                ).update(is_default=False)
            addresses_moved = Address.objects.filter(user=dup_user).update(user=canonical_user)
            stats["addresses_moved"] += addresses_moved

            # Delete OneToOne related records (they can't be reassigned if canonical already has them)
            try:
                if hasattr(dup_user, "profile"):
                    dup_user.profile.delete()
            except Exception:
                pass

            try:
                if hasattr(dup_user, "communication_preferences"):
                    dup_user.communication_preferences.delete()
            except Exception:
                pass

            # Delete the duplicate user
            logger.info(
                f"Merging guest user {dup_user.username} (pk={dup_user.pk}) "
                f"into {canonical_user.username} (pk={canonical_user.pk}): "
                f"{orders_moved} orders, {addresses_moved} addresses"
            )
            dup_user.delete()
            stats["users_deleted"] += 1

        return stats

    @staticmethod
    def merge_all_guests_for_email(email: str) -> tuple[Optional["User"], dict[str, Any]]:
        """
        Find all guest users for an email and merge them into one canonical user.

        Picks the most recently created guest as canonical (most likely to
        have current name/address info).

        Args:
            email: Email address to consolidate

        Returns:
            Tuple of (canonical_user or None, merge_stats)
        """
        normalized_email = AccountCreationService._normalize_email(email)
        guest_users = list(
            guest_accounts(User.objects.filter(email__iexact=normalized_email)).order_by(
                "-date_joined"
            )
        )

        if len(guest_users) <= 1:
            return (guest_users[0] if guest_users else None), {
                "orders_moved": 0,
                "addresses_moved": 0,
                "users_deleted": 0,
            }

        canonical = guest_users[0]  # Most recent
        duplicates = guest_users[1:]

        stats = AccountCreationService.merge_guest_users(canonical, duplicates)
        logger.info(
            f"Merged {len(duplicates)} duplicate guest(s) for {normalized_email} "
            f"into {canonical.username}"
        )
        return canonical, stats

    @staticmethod
    def get_account_creation_context(user: User | None = None) -> dict[str, Any]:
        """
        Get context data for account creation UI

        Args:
            user: Optional user for pre-filling data

        Returns:
            Dictionary with context data including social auth providers
        """
        from core.utils import get_site_settings

        settings = get_site_settings()

        # Get enabled social auth providers
        social_providers = []
        if settings.show_social_auth_on_account_creation:
            try:
                from allauth.socialaccount import providers

                provider_list = providers.registry.get_list()
                social_providers = [
                    {"provider": p.id, "display_name": p.name} for p in provider_list
                ]
            except Exception as e:
                logger.warning(f"Failed to get social providers: {e}")

        return {
            "account_creation_message": settings.effective_account_creation_message,
            "show_social_auth": settings.show_social_auth_on_account_creation,
            "social_providers": social_providers,
            "prefill_email": user.email if user else "",
            "prefill_first_name": user.first_name if user else "",
            "prefill_last_name": user.last_name if user else "",
        }

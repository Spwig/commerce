import logging

from cryptography.fernet import Fernet
from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

logger = logging.getLogger(__name__)


class SSOProviderConfig(models.Model):
    """
    Singleton model for enterprise SSO (OIDC) provider configuration.

    Uses pk=1 pattern like SiteSettings. Stores OIDC provider endpoints,
    client credentials, claims mapping, and role mapping configuration.
    """

    # Display
    provider_name = models.CharField(
        max_length=100,
        default="SSO",
        verbose_name=_("Provider Name"),
        help_text=_(
            "Display name for the SSO button, e.g. 'Microsoft', 'Okta', 'Google Workspace'"
        ),
    )

    # OIDC Core Settings
    oidc_discovery_url = models.URLField(
        max_length=500,
        blank=True,
        verbose_name=_("OIDC Discovery URL"),
        help_text=_(
            "OpenID Connect discovery endpoint (e.g. https://login.microsoftonline.com/{tenant}/v2.0/.well-known/openid-configuration)"
        ),
    )
    oidc_authorization_endpoint = models.URLField(
        max_length=500,
        blank=True,
        verbose_name=_("Authorization Endpoint"),
    )
    oidc_token_endpoint = models.URLField(
        max_length=500,
        blank=True,
        verbose_name=_("Token Endpoint"),
    )
    oidc_userinfo_endpoint = models.URLField(
        max_length=500,
        blank=True,
        verbose_name=_("UserInfo Endpoint"),
    )
    oidc_issuer = models.CharField(
        max_length=500,
        blank=True,
        verbose_name=_("Issuer"),
        help_text=_(
            "The identity provider's issuer, as its discovery document names it. "
            "Auto-Discover fills it in, and sign-ins fill it in from the Discovery URL "
            "when it is blank. With endpoints entered by hand, copy it from your "
            "provider. SSO links people to accounts under this name."
        ),
    )
    oidc_jwks_endpoint = models.URLField(
        max_length=500,
        blank=True,
        verbose_name=_("JWKS Endpoint"),
    )
    oidc_end_session_endpoint = models.URLField(
        max_length=500,
        blank=True,
        verbose_name=_("End Session Endpoint"),
        help_text=_("Used for single sign-out (optional)"),
    )

    # Client credentials
    oidc_client_id = models.CharField(
        max_length=255,
        blank=True,
        verbose_name=_("Client ID"),
        help_text=_("Application/Client ID from your identity provider"),
    )
    oidc_client_secret_encrypted = models.BinaryField(
        blank=True,
        default=b"",
        verbose_name=_("Client Secret (Encrypted)"),
    )

    # Claims mapping
    claim_email = models.CharField(
        max_length=100,
        default="email",
        verbose_name=_("Email Claim"),
        help_text=_("OIDC claim field for user email address"),
    )
    claim_first_name = models.CharField(
        max_length=100,
        default="given_name",
        verbose_name=_("First Name Claim"),
        help_text=_("OIDC claim field for first name"),
    )
    claim_last_name = models.CharField(
        max_length=100,
        default="family_name",
        verbose_name=_("Last Name Claim"),
        help_text=_("OIDC claim field for last name"),
    )
    claim_groups = models.CharField(
        max_length=100,
        default="groups",
        blank=True,
        verbose_name=_("Groups Claim"),
        help_text=_(
            "OIDC claim field for group memberships (leave blank to disable group mapping)"
        ),
    )
    idp_verifies_emails = models.BooleanField(
        default=False,
        verbose_name=_("My identity provider only issues verified email addresses"),
        help_text=_(
            "Single sign-on matches people to accounts by email address, so Spwig only "
            "accepts an address your identity provider marks as verified (the "
            "email_verified claim). Some providers, such as Microsoft Entra ID, usually "
            "leave that claim out. Turn this on to accept sign-ins without it, but only "
            "if your provider never lets users set or change their own email address: "
            "for example a single-tenant directory with no guest users. A sign-in whose "
            "address is marked as not verified is always refused. email_verified only "
            "speaks for the 'email' claim: if the Email Claim above is another one "
            "(such as upn or preferred_username), sign-ins are accepted only with this "
            "on. It has no effect with Microsoft Entra ID's multi-tenant endpoints "
            "(common, organizations, consumers), where any organisation can sign in."
        ),
    )

    # Role mapping
    staff_groups = models.TextField(
        blank=True,
        verbose_name=_("Staff Groups"),
        help_text=_("Comma-separated group names or IDs that grant staff status"),
    )
    superuser_groups = models.TextField(
        blank=True,
        verbose_name=_("Superuser Groups"),
        help_text=_("Comma-separated group names or IDs that grant superuser status"),
    )

    # Scopes
    oidc_scopes = models.CharField(
        max_length=500,
        default="openid email profile",
        verbose_name=_("OIDC Scopes"),
        help_text=_("Space-separated OIDC scopes to request"),
    )

    # Behavior
    auto_create_users = models.BooleanField(
        default=False,
        verbose_name=_("Auto-Create Users"),
        help_text=_(
            "Automatically create a user account when an SSO user signs in for the first time"
        ),
    )
    restrict_to_staff = models.BooleanField(
        default=True,
        verbose_name=_("Restrict to Staff"),
        help_text=_(
            "Only allow existing staff users to sign in via SSO. Disable to allow SSO user auto-creation."
        ),
    )

    class Meta:
        verbose_name = _("SSO Provider Configuration")
        verbose_name_plural = _("SSO Provider Configuration")

    def __str__(self):
        return f"SSO Provider: {self.provider_name}"

    @classmethod
    def get_config(cls):
        """Get or create the singleton SSO configuration."""
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    MULTI_TENANT_ENTRA_HOSTS = ("login.microsoftonline.com", "login.microsoft.com")
    MULTI_TENANT_ENTRA_TENANTS = ("common", "organizations", "consumers")

    def uses_multi_tenant_entra_endpoint(self):
        """Tell whether the provider is Microsoft Entra ID's multi-tenant endpoint, open to any tenant."""
        from urllib.parse import urlparse

        for url in (self.oidc_discovery_url, self.oidc_authorization_endpoint):
            parsed = urlparse((url or "").strip())
            tenant = parsed.path.strip("/").split("/", 1)[0].lower()
            if (
                parsed.hostname in self.MULTI_TENANT_ENTRA_HOSTS
                and tenant in self.MULTI_TENANT_ENTRA_TENANTS
            ):
                return True
        return False

    @property
    def is_configured(self):
        """Check if the SSO provider has minimum required configuration."""
        return bool(
            self.oidc_client_id
            and self.oidc_client_secret_encrypted
            and (self.oidc_discovery_url or self.oidc_authorization_endpoint)
        )

    def set_client_secret(self, plain_secret):
        """Encrypt and store the client secret."""
        if not plain_secret:
            self.oidc_client_secret_encrypted = b""
            return

        encryption_key = getattr(settings, "EMAIL_ENCRYPTION_KEY", None)
        if not encryption_key:
            if not settings.DEBUG:
                raise ValueError(
                    "EMAIL_ENCRYPTION_KEY is not set, so the client secret can't be stored encrypted."
                )
            logger.warning(
                "EMAIL_ENCRYPTION_KEY not set - storing client secret unencrypted (DEBUG)"
            )
            self.oidc_client_secret_encrypted = plain_secret.encode()
            return

        if isinstance(encryption_key, str):
            encryption_key = encryption_key.encode()

        f = Fernet(encryption_key)
        self.oidc_client_secret_encrypted = f.encrypt(plain_secret.encode())

    def get_client_secret(self):
        """Decrypt and return the client secret."""
        if not self.oidc_client_secret_encrypted:
            return ""

        encrypted = self.oidc_client_secret_encrypted
        if isinstance(encrypted, memoryview):
            encrypted = bytes(encrypted)

        if not encrypted:
            return ""

        from core.services.plaintext_secrets import looks_like_fernet_token

        encryption_key = getattr(settings, "EMAIL_ENCRYPTION_KEY", None)
        if encryption_key:
            if isinstance(encryption_key, str):
                encryption_key = encryption_key.encode()
            try:
                return Fernet(encryption_key).decrypt(encrypted).decode()
            except Exception:
                pass

        if looks_like_fernet_token(encrypted):
            # Encrypted, but not with the key this store has (or it has none). Never hand
            # the ciphertext to the identity provider as if it were the secret.
            logger.error(
                "Failed to decrypt SSO client secret: EMAIL_ENCRYPTION_KEY is missing or wrong"
            )
            return ""

        # Saved in plain text before the store had a key (source installs before 1.9.2, or
        # DEBUG without a key). manage.py encrypt_plaintext_secrets encrypts it.
        try:
            plain = encrypted.decode()
        except UnicodeDecodeError:
            logger.error("Failed to decrypt SSO client secret")
            return ""
        if encryption_key:
            logger.warning("SSO client secret is stored unencrypted")
        return plain


class SSOIdentity(models.Model):
    """
    An identity-provider account linked to a Spwig account.

    The identity provider names a person by its issuer and a subject ("sub") that
    never changes, while their email address can. Once linked, single sign-on finds
    the account through this link and never by email again. An account is linked
    on its first SSO sign-in, and only if it may be (enterprise_sso.identities).
    """

    issuer = models.CharField(
        max_length=500,
        verbose_name=_("Issuer"),
        help_text=_("The identity provider the subject belongs to"),
    )
    subject = models.CharField(
        max_length=255,
        verbose_name=_("Subject"),
        help_text=_("The identity provider's permanent identifier for the person"),
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="sso_identities",
        verbose_name=_("User"),
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_("Created At"))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_("Updated At"))

    class Meta:
        verbose_name = _("SSO Identity")
        verbose_name_plural = _("SSO Identities")
        constraints = [
            models.UniqueConstraint(
                fields=["issuer", "subject"], name="enterprise_sso_identity_unique_subject"
            ),
        ]
        indexes = [
            models.Index(fields=["user", "issuer"], name="enterprise_sso_identity_user"),
        ]

    def __str__(self):
        return f"{self.subject} @ {self.issuer} -> user {self.user_id}"

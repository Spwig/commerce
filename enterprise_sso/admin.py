from django import forms
from django.conf import settings
from django.contrib import admin
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from core.outbound_http import OutboundURLRefused, check_identity_provider_url

from .models import SSOIdentity, SSOProviderConfig

# Every SSO address: the store fetches some of them itself at sign-in.
SSO_URL_FIELDS = (
    "oidc_discovery_url",
    "oidc_authorization_endpoint",
    "oidc_token_endpoint",
    "oidc_userinfo_endpoint",
    "oidc_jwks_endpoint",
    "oidc_end_session_endpoint",
)


class SSOProviderConfigForm(forms.ModelForm):
    """Custom form that handles the encrypted client secret field."""

    # Plain text field for input — not stored directly in the model
    oidc_client_secret = forms.CharField(
        required=False,
        widget=forms.PasswordInput(
            attrs={
                "placeholder": _("Enter client secret (leave blank to keep current)"),
                "autocomplete": "off",
            }
        ),
        label=_("Client Secret"),
        help_text=_("Application/Client secret from your identity provider. Stored encrypted."),
    )

    class Meta:
        model = SSOProviderConfig
        fields = [
            "provider_name",
            "oidc_discovery_url",
            "oidc_authorization_endpoint",
            "oidc_token_endpoint",
            "oidc_userinfo_endpoint",
            "oidc_jwks_endpoint",
            "oidc_end_session_endpoint",
            "oidc_issuer",
            "oidc_client_id",
            "claim_email",
            "claim_first_name",
            "claim_last_name",
            "claim_groups",
            "idp_verifies_emails",
            "staff_groups",
            "superuser_groups",
            "oidc_scopes",
            "auto_create_users",
            "restrict_to_staff",
        ]
        widgets = {
            "staff_groups": forms.Textarea(attrs={"rows": 2}),
            "superuser_groups": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Show whether a secret is currently set
        if self.instance and self.instance.pk and self.instance.oidc_client_secret_encrypted:
            self.fields["oidc_client_secret"].help_text = _(
                "A client secret is currently configured. Leave blank to keep it, or enter a new value to replace it."
            )

    def clean_oidc_client_secret(self):
        secret = self.cleaned_data.get("oidc_client_secret", "")
        if secret and not settings.EMAIL_ENCRYPTION_KEY and not settings.DEBUG:
            raise forms.ValidationError(
                _(
                    "The client secret can't be stored encrypted because EMAIL_ENCRYPTION_KEY "
                    "is not set on this server."
                )
            )
        return secret

    def clean(self):
        cleaned = super().clean()
        # The same rules as the sign-in requests themselves: https, never a
        # link-local or cloud metadata address, and a private address only on
        # a self-hosted store.
        for field in SSO_URL_FIELDS:
            url = cleaned.get(field)
            if not url:
                continue
            try:
                check_identity_provider_url(url)
            except OutboundURLRefused:
                self.add_error(
                    field,
                    _("Use an https address on a host this store is allowed to connect to."),
                )
        if cleaned.get("idp_verifies_emails"):
            probe = SSOProviderConfig(
                oidc_discovery_url=cleaned.get("oidc_discovery_url") or "",
                oidc_authorization_endpoint=cleaned.get("oidc_authorization_endpoint") or "",
            )
            if probe.uses_multi_tenant_entra_endpoint():
                self.add_error(
                    "idp_verifies_emails",
                    _(
                        "Microsoft Entra ID's multi-tenant endpoints (common, organizations, "
                        "consumers) let any organisation sign in, so their addresses can't be "
                        "trusted this way. Use your own tenant's endpoint, or leave this off."
                    ),
                )
        return cleaned

    def save(self, commit=True):
        instance = super().save(commit=False)
        plain_secret = self.cleaned_data.get("oidc_client_secret", "")
        if plain_secret:
            instance.set_client_secret(plain_secret)
        if commit:
            instance.save()
        return instance


@admin.register(SSOProviderConfig)
class SSOProviderConfigAdmin(admin.ModelAdmin):
    form = SSOProviderConfigForm
    change_form_template = "admin/enterprise_sso/ssoproviderconfig/change_form.html"

    fieldsets = (
        (
            _("Provider"),
            {
                "fields": ("provider_name",),
            },
        ),
        (
            _("OIDC Discovery"),
            {
                "fields": ("oidc_discovery_url",),
            },
        ),
        (
            _("OIDC Endpoints"),
            {
                "fields": (
                    "oidc_authorization_endpoint",
                    "oidc_token_endpoint",
                    "oidc_userinfo_endpoint",
                    "oidc_jwks_endpoint",
                    "oidc_end_session_endpoint",
                    "oidc_issuer",
                ),
            },
        ),
        (
            _("Client Credentials"),
            {
                "fields": ("oidc_client_id", "oidc_client_secret"),
            },
        ),
        (
            _("Claims Mapping"),
            {
                "fields": (
                    "claim_email",
                    "claim_first_name",
                    "claim_last_name",
                    "claim_groups",
                    "idp_verifies_emails",
                ),
            },
        ),
        (
            _("Role Mapping"),
            {
                "fields": ("staff_groups", "superuser_groups"),
            },
        ),
        (
            _("Scopes & Behavior"),
            {
                "fields": ("oidc_scopes", "auto_create_users", "restrict_to_staff"),
            },
        ),
    )

    def has_add_permission(self, request):
        # Singleton — only allow adding if the user has the add permission
        # and no config exists yet.
        return super().has_add_permission(request) and not SSOProviderConfig.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

    def change_view(self, request, object_id, form_url="", extra_context=None):
        extra_context = extra_context or {}
        if object_id:
            try:
                obj = self.get_object(request, object_id)
                if obj:
                    extra_context["is_configured"] = obj.is_configured
                    extra_context["callback_url"] = request.build_absolute_uri(
                        reverse("oidc_authentication_callback")
                    )
                    extra_context["discover_url"] = reverse("oidc_discover")
            except Exception:
                pass
        return super().change_view(request, object_id, form_url, extra_context)

    def changelist_view(self, request, extra_context=None):
        """Redirect changelist to the singleton change page.

        Fetch the existing singleton without creating it so a view-only GET
        never mutates the database. When no configuration exists, hand off to
        the add view, whose own add-permission check controls creation.
        """
        if not self.has_view_or_change_permission(request):
            raise PermissionDenied

        config = SSOProviderConfig.objects.filter(pk=1).first()
        if config is not None:
            return redirect("admin:enterprise_sso_ssoproviderconfig_change", config.pk)
        return redirect("admin:enterprise_sso_ssoproviderconfig_add")


@admin.register(SSOIdentity)
class SSOIdentityAdmin(admin.ModelAdmin):
    """
    The identity-provider people linked to accounts by single sign-on.

    Read-only: links are made by successful SSO sign-ins. Deleting one unlinks the
    person; their next SSO sign-in is then matched to an account afresh
    (enterprise_sso.identities). Superuser-only, like the SSO settings.
    """

    list_display = ("user", "user_email", "issuer", "subject", "created_at")
    list_select_related = ("user",)
    search_fields = ("subject", "user__email", "user__username")
    ordering = ("-created_at",)
    fields = ("user", "issuer", "subject", "created_at", "updated_at")
    readonly_fields = fields

    @admin.display(description=_("Email"), ordering="user__email")
    def user_email(self, obj):
        return obj.user.email

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

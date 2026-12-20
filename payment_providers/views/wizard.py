"""
Provider Connection Wizard Views
Multi-step wizard for connecting payment API providers
"""

import json
import logging

from django.contrib import messages
from django.contrib.admin.models import ADDITION, CHANGE, LogEntry
from django.contrib.admin.views.decorators import staff_member_required
from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils.crypto import get_random_string
from django.utils.decorators import method_decorator
from django.utils.translation import gettext as _
from django.views import View

from staff_roles.decorators import requires_category_access

logger = logging.getLogger(__name__)

from component_updates.integration_paths import INTEGRATIONS_DIR
from component_updates.models import ComponentRegistry
from payment_providers.models import PaymentProviderAccount
from payment_providers.providers.loader import load_provider_manifest
from payment_providers.providers.registry import ProviderRegistry
from payment_providers.services.account_setup import (
    changed_fields,
    credential_form_fields,
    encrypt_for_account,
    keep_saved_secrets,
)
from payment_providers.utils.encryption import decrypt_credentials
from providers_common.utils import load_manifest_translations, validate_dual_environment_credentials


class WizardSessionMixin:
    """Mixin for managing wizard session data"""

    SESSION_KEY = "payment_provider_wizard_data"

    # Whether a form only counts if it belongs to the run in the session
    needs_current_setup = False

    def get_wizard_data(self):
        """Get wizard data from session"""
        return self.request.session.get(self.SESSION_KEY, {})

    def set_wizard_data(self, data):
        """Set wizard data in session"""
        self.request.session[self.SESSION_KEY] = data
        self.request.session.modified = True

    def update_wizard_data(self, **kwargs):
        """Update wizard data with new values"""
        data = self.get_wizard_data()
        data.update(kwargs)
        self.set_wizard_data(data)

    def clear_wizard_data(self):
        """Clear wizard data from session"""
        if self.SESSION_KEY in self.request.session:
            del self.request.session[self.SESSION_KEY]

    def start_wizard(self, **data):
        """Begin anew, for one provider or one account.

        The random ``setup`` goes into the forms. It ties them to this run: two windows share
        a session, and the keys typed into one must not end up in the account of the other.
        """
        self.set_wizard_data({"setup": get_random_string(16), **data})

    def is_current_setup(self):
        """Whether the submitted form belongs to the run that is in the session."""
        return self.request.POST.get("setup") == self.get_wizard_data().get("setup")

    def get_account(self):
        """The existing account whose keys are being changed, or None for a new one."""
        account_id = self.get_wizard_data().get("account_id")
        if not account_id:
            return None
        return PaymentProviderAccount.objects.select_related("component").get(pk=account_id)

    def get_saved_credentials(self):
        """The keys entered in this wizard, otherwise those of the account being changed."""
        saved = self.get_wizard_data().get("credentials")
        if not saved:
            account = self.get_account()
            saved = (account and account.credentials_encrypted) or {}
        try:
            return decrypt_credentials(saved)
        except ValueError:
            # Saved with another secret key, so every key has to be entered again
            return {}

    def log_change(self, account, action, change):
        """Record in the account's history who has changed which keys. Never the keys."""
        LogEntry.objects.log_actions(
            self.request.user.pk, [account], action, json.dumps([change]), single_object=True
        )

    def account_is_gone(self):
        """Send the user back to the list if the account was deleted in the meantime."""
        self.clear_wizard_data()
        messages.error(self.request, _("This payment provider account no longer exists."))
        return redirect("admin:payment_providers_paymentprovideraccount_changelist")

    def dispatch(self, request, *args, **kwargs):
        self.request = request
        if request.method == "POST" and self.needs_current_setup and not self.is_current_setup():
            messages.error(
                request,
                _(
                    "Another payment provider was opened in a different window. "
                    "Nothing was saved. Please start again."
                ),
            )
            return redirect("admin:payment_providers_paymentprovideraccount_changelist")
        try:
            return super().dispatch(request, *args, **kwargs)
        except PaymentProviderAccount.DoesNotExist:
            return self.account_is_gone()


@method_decorator(staff_member_required, name="dispatch")
@method_decorator(requires_category_access("payments"), name="dispatch")
class ProviderWizardStep1View(WizardSessionMixin, View):
    """
    Step 1: Select Provider
    Displays available payment providers from ComponentRegistry
    """

    template_name = "admin/payment_providers/wizard/step1_select.html"

    def get(self, request):
        """Display provider selection"""
        # Clear any existing wizard data when starting fresh
        self.clear_wizard_data()

        if request.GET.get("account"):
            return self.change_account(request.GET["account"])

        # Auto-skip if provider pre-selected from browse page
        provider_slug = request.GET.get("provider")
        if provider_slug:
            try:
                component = ComponentRegistry.objects.get(
                    slug=provider_slug, component_type="payment_provider"
                )
                self.start_wizard(
                    component_id=component.id,
                    component_name=component.name,
                    component_slug=component.slug,
                )
                return redirect("payment_providers:wizard_step2")
            except ComponentRegistry.DoesNotExist:
                pass  # Fall through to normal step 1

        # Get all payment provider components
        components = ComponentRegistry.objects.filter(component_type="payment_provider").order_by(
            "name"
        )

        # Split into healthy providers (registry + files present + manifest
        # loads) and broken providers (registry row exists but the on-disk
        # package is missing or unreadable). Broken ones get surfaced in the
        # template so the admin can repair them, instead of silently
        # disappearing from the list — which is what used to happen when a
        # Docker volume reset emptied components_data/.
        from component_updates.integration_paths import INTEGRATIONS_DIR

        provider_data = []
        broken_providers = []

        for component in components:
            provider_dir = INTEGRATIONS_DIR / "payment_provider" / component.slug / "current"
            broken_reason = None

            if not provider_dir.exists():
                broken_reason = _("Provider files missing on disk")
            else:
                try:
                    manifest = load_provider_manifest(provider_dir)
                except Exception as exc:
                    logger.warning(
                        "Could not load manifest for payment_provider '%s' at %s: %s",
                        component.slug,
                        provider_dir,
                        exc,
                    )
                    broken_reason = _("Provider manifest could not be loaded")
                    manifest = None

                if manifest:
                    provider_data.append(
                        {
                            "component": component,
                            "manifest": manifest,
                            "capabilities": manifest.get("capabilities", {}),
                        }
                    )
                elif not broken_reason:
                    broken_reason = _("Provider manifest is empty or invalid")

            if broken_reason:
                logger.warning(
                    "Hiding payment_provider '%s' from wizard: %s",
                    component.slug,
                    broken_reason,
                )
                broken_providers.append(
                    {
                        "component": component,
                        "reason": broken_reason,
                        "expected_dir": str(provider_dir),
                    }
                )

        context = {
            "title": _("Connect Payment Provider - Select Provider"),
            "providers": provider_data,
            "broken_providers": broken_providers,
            "step": 1,
        }

        return render(request, self.template_name, context)

    def change_account(self, account_id):
        """Start the wizard with an existing account, to change its keys and settings."""
        try:
            account = PaymentProviderAccount.objects.select_related("component").get(pk=account_id)
        except (PaymentProviderAccount.DoesNotExist, ValidationError, ValueError):
            return self.account_is_gone()
        self.start_wizard(
            account_id=str(account.pk),
            component_id=account.component_id,
            component_name=account.component.name,
            component_slug=account.component.slug,
            display_name=account.display_name,
            checkout_mode=account.checkout_mode,
            is_active=account.is_active,
            is_default=account.is_default,
            sort_order=account.sort_order,
        )
        return redirect("payment_providers:wizard_step3")

    def post(self, request):
        """Handle provider selection"""
        component_id = request.POST.get("component_id")

        if not component_id:
            messages.error(request, _("Please select a provider."))
            return redirect("payment_providers:wizard_step1")

        try:
            component = ComponentRegistry.objects.get(
                id=component_id, component_type="payment_provider"
            )
        except (ComponentRegistry.DoesNotExist, ValueError, TypeError):
            # A non-numeric component_id (e.g. "abc") makes the integer PK lookup
            # raise ValueError/TypeError rather than DoesNotExist; treat it as an
            # invalid selection instead of surfacing an unhandled 500.
            messages.error(request, _("Invalid provider selected."))
            return redirect("payment_providers:wizard_step1")

        # Nothing from an earlier run may stay: not its account, its keys or its connection test
        self.start_wizard(
            component_id=component_id,
            component_name=component.name,
            component_slug=component.slug,
        )

        return redirect("payment_providers:wizard_step2")


@method_decorator(staff_member_required, name="dispatch")
@method_decorator(requires_category_access("payments"), name="dispatch")
class ProviderWizardStep2View(WizardSessionMixin, View):
    """
    Step 2: Setup Instructions
    Shows provider-specific setup instructions from setup_instructions.html
    """

    template_name = "admin/payment_providers/wizard/step2_setup.html"

    def get(self, request):
        """Display setup instructions"""
        wizard_data = self.get_wizard_data()
        component_id = wizard_data.get("component_id")

        if not component_id:
            messages.warning(request, _("Please select a provider first."))
            return redirect("payment_providers:wizard_step1")

        try:
            component = ComponentRegistry.objects.get(id=component_id)

            # Get component path
            component_path = INTEGRATIONS_DIR / "payment_provider" / component.slug / "current"
            instructions_file = component_path / "setup_instructions.html"

            setup_instructions = ""
            if instructions_file.exists():
                # Read the setup instructions HTML file
                from django.template import Context, Template
                from django.utils.safestring import mark_safe

                with open(instructions_file, encoding="utf-8") as f:
                    instructions_content = f.read()

                # Render it as a Django template to support {% trans %} tags
                template = Template(instructions_content)
                context = Context({"provider": {"component": component}})
                setup_instructions = mark_safe(template.render(context))

            # Load manifest for signup URL
            manifest = load_provider_manifest(component_path) if component_path.exists() else None
            signup_url = manifest.get("signup_url", "") if manifest else ""

        except Exception as e:
            messages.error(request, _("Error loading provider: %(error)s") % {"error": str(e)})
            return redirect("payment_providers:wizard_step1")

        # Load manifest translations for i18n
        try:
            manifest_translations = load_manifest_translations(component_path)
        except Exception:
            manifest_translations = None

        context = {
            "title": _("Connect Payment Provider - Setup Instructions"),
            "provider": {"component": component, "signup_url": signup_url},
            "setup_instructions": setup_instructions,
            "component_id": component_id,
            "step": 2,
            "manifest_translations": manifest_translations,
        }

        return render(request, self.template_name, context)

    def post(self, request):
        """Handle continue to credentials"""
        return redirect("payment_providers:wizard_step3")


@method_decorator(staff_member_required, name="dispatch")
@method_decorator(requires_category_access("payments"), name="dispatch")
class ProviderWizardStep3View(WizardSessionMixin, View):
    """
    Step 3: Enter Credentials
    Dynamic form based on provider's credential schema
    """

    template_name = "admin/payment_providers/wizard/step3_credentials.html"
    needs_current_setup = True

    def get(self, request):
        """Display credentials form"""
        wizard_data = self.get_wizard_data()
        component_id = wizard_data.get("component_id")

        if not component_id:
            messages.warning(request, _("Please select a provider first."))
            return redirect("payment_providers:wizard_step1")

        try:
            component = ComponentRegistry.objects.get(id=component_id)

            # Get component path and load manifest
            component_path = INTEGRATIONS_DIR / "payment_provider" / component.slug / "current"
            manifest = load_provider_manifest(component_path) if component_path.exists() else None

            if not manifest:
                messages.error(request, _("Could not load provider configuration."))
                return redirect("payment_providers:wizard_step1")

            credential_schema = manifest.get("credential_schema", {})

        except Exception as e:
            messages.error(request, _("Error loading provider: %(error)s") % {"error": str(e)})
            return redirect("payment_providers:wizard_step1")

        # Pre-populate when navigating back, or with the account that is being changed
        saved_display_name = wizard_data.get("display_name", "")
        saved_checkout_mode = wizard_data.get("checkout_mode", "hosted")

        context = {
            "title": _("Connect Payment Provider - Enter Credentials"),
            "provider": {"component": component},
            "credential_schema": credential_form_fields(
                credential_schema, self.get_saved_credentials()
            ),
            "component_id": component_id,
            "account": self.get_account(),
            "step": 3,
            "setup": wizard_data.get("setup", ""),
            "saved_display_name": saved_display_name,
            "saved_checkout_mode": saved_checkout_mode,
        }

        return render(request, self.template_name, context)

    def post(self, request):
        """Handle credentials submission"""
        wizard_data = self.get_wizard_data()
        component_id = wizard_data.get("component_id")

        if not component_id:
            return redirect("payment_providers:wizard_step1")

        try:
            component = ComponentRegistry.objects.get(id=component_id)

            # Get component path and load manifest
            component_path = INTEGRATIONS_DIR / "payment_provider" / component.slug / "current"
            manifest = load_provider_manifest(component_path) if component_path.exists() else None
            credential_schema = manifest.get("credential_schema", {}) if manifest else {}
        except Exception:
            messages.error(request, _("Error loading provider configuration."))
            return redirect("payment_providers:wizard_step1")

        # Validate and collect credentials from POST data
        # Use dual-environment validation for payment providers (supports test + live credentials)
        data = keep_saved_secrets(credential_schema, request.POST, self.get_saved_credentials())
        credentials, errors = validate_dual_environment_credentials(credential_schema, data)

        # Get basic configuration
        display_name = request.POST.get("display_name", "").strip()
        checkout_mode = request.POST.get("checkout_mode", "hosted")

        # Validate checkout_mode against the model's declared choices. Model.objects
        # .create() skips choice validation, so without this an invalid value would
        # persist an account that is neither "hosted" nor "integrated".
        valid_checkout_modes = {
            value
            for value, _label in PaymentProviderAccount._meta.get_field("checkout_mode").choices
        }

        if not display_name:
            errors.append(_("Display name is required."))

        if checkout_mode not in valid_checkout_modes:
            errors.append(_("Please select a valid checkout mode."))

        if errors:
            for error in errors:
                messages.error(request, error)
            return self.get(request)

        # Store credentials and config in session. Any prior connection test was
        # run against the previous credentials, so invalidate it: otherwise a
        # stale connection_test_passed=True would let step 5 save these new,
        # untested credentials as connection_status="connected".
        self.update_wizard_data(
            credentials=encrypt_for_account(credential_schema, credentials),
            display_name=display_name,
            checkout_mode=checkout_mode,
            test_result=None,
            connection_test_passed=False,
        )

        return redirect("payment_providers:wizard_step4")


@method_decorator(staff_member_required, name="dispatch")
@method_decorator(requires_category_access("payments"), name="dispatch")
class ProviderWizardStep4View(WizardSessionMixin, View):
    """
    Step 4: Test Connection
    Tests the provider connection with entered credentials
    """

    template_name = "admin/payment_providers/wizard/step4_test.html"
    needs_current_setup = True

    def get(self, request):
        """Display test connection page"""
        wizard_data = self.get_wizard_data()

        if not wizard_data.get("component_id") or not wizard_data.get("credentials"):
            messages.warning(request, _("Please complete previous steps first."))
            return redirect("payment_providers:wizard_step1")

        # Handle retry - clear previous test result to re-run
        if request.GET.get("retry"):
            self.update_wizard_data(test_result=None, connection_test_passed=False)
            return redirect("payment_providers:wizard_step4")

        component_id = wizard_data.get("component_id")

        try:
            component = ComponentRegistry.objects.get(id=component_id)
        except ComponentRegistry.DoesNotExist:
            messages.error(request, _("Provider not found."))
            return redirect("payment_providers:wizard_step1")

        context = {
            "title": _("Connect Payment Provider - Test Connection"),
            "provider": {"component": component},
            "component_id": component_id,
            "step": 4,
            "setup": wizard_data.get("setup", ""),
            "test_result": wizard_data.get("test_result"),
        }

        return render(request, self.template_name, context)

    def post(self, request):
        """Perform connection test"""
        wizard_data = self.get_wizard_data()
        component_id = wizard_data.get("component_id")
        credentials = self.get_saved_credentials() if wizard_data.get("credentials") else {}

        if not component_id or not credentials:
            return JsonResponse({"success": False, "error": "Missing data"}, status=400)

        try:
            component = ComponentRegistry.objects.get(id=component_id)

            # Get provider class from registry
            provider_class = ProviderRegistry.get_provider(component.slug)

            if not provider_class:
                test_result = {
                    "success": False,
                    "error_message": _("Provider implementation not found."),
                }
            else:
                # Create temporary provider instance
                provider = provider_class(credentials=credentials)

                # Test connection
                test_result = provider.test_connection()

                # Normalize keys for template (providers return 'message'/'details',
                # template expects 'error_message'/'error_details')
                if not test_result.get("success"):
                    if "message" in test_result and "error_message" not in test_result:
                        test_result["error_message"] = test_result["message"]
                    if "details" in test_result and "error_details" not in test_result:
                        details = test_result["details"]
                        if isinstance(details, dict):
                            test_result["error_details"] = "\n".join(
                                f"{k}: {v}" for k, v in details.items()
                            )
                        else:
                            test_result["error_details"] = str(details)

            # Store test result in session
            self.update_wizard_data(
                test_result=test_result,
                connection_test_passed=test_result.get("success", False),
            )

            # For AJAX requests, return JSON
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return JsonResponse(test_result)

            # For regular POST, redirect back to show results
            return redirect("payment_providers:wizard_step4")

        except Exception as e:
            test_result = {
                "success": False,
                "error_message": str(e),
            }
            # A failed re-test must clear any previously stored success flag,
            # otherwise step 5 keeps accepting the stale connection_test_passed.
            self.update_wizard_data(test_result=test_result, connection_test_passed=False)

            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return JsonResponse(test_result, status=500)

            return redirect("payment_providers:wizard_step4")


@method_decorator(staff_member_required, name="dispatch")
@method_decorator(requires_category_access("payments"), name="dispatch")
class ProviderWizardStep5View(WizardSessionMixin, View):
    """
    Step 5: Configure & Save
    Final configuration and save provider account
    """

    template_name = "admin/payment_providers/wizard/step5_configure.html"
    needs_current_setup = True

    def get(self, request):
        """Display configuration form"""
        wizard_data = self.get_wizard_data()

        # Verify all required data is present
        if not all(
            [
                wizard_data.get("component_id"),
                wizard_data.get("credentials"),
                wizard_data.get("connection_test_passed"),
            ]
        ):
            messages.warning(request, _("Please complete all previous steps."))
            return redirect("payment_providers:wizard_step1")

        component_id = wizard_data.get("component_id")

        try:
            component = ComponentRegistry.objects.get(id=component_id)

            # Load manifest for settings schema
            component_path = INTEGRATIONS_DIR / "payment_provider" / component.slug / "current"
            manifest = load_provider_manifest(component_path) if component_path.exists() else None
            settings_schema = manifest.get("settings_schema", {}) if manifest else {}

            # The account's own settings in place of the provider's suggestions
            account = self.get_account()
            for name, value in ((account and account.settings) or {}).items():
                if name in settings_schema:
                    settings_schema[name]["default"] = value

            # Generate webhook URL
            webhook_url = request.build_absolute_uri(f"/webhooks/payments/{component.slug}/")

        except ComponentRegistry.DoesNotExist:
            messages.error(request, _("Provider not found."))
            return redirect("payment_providers:wizard_step1")

        context = {
            "title": _("Connect Payment Provider - Configure"),
            "provider": {"component": component},
            "component_id": component_id,
            "settings_schema": settings_schema,
            "webhook_url": webhook_url,
            "account": account,
            "form": {
                "is_active": {"value": wizard_data.get("is_active", True)},
                "is_default": {"value": wizard_data.get("is_default", False)},
                "sort_order": {"value": wizard_data.get("sort_order", 0)},
            },
            "step": 5,
            "setup": wizard_data.get("setup", ""),
        }

        return render(request, self.template_name, context)

    def post(self, request):
        """Save provider account"""
        wizard_data = self.get_wizard_data()

        # Enforce completion of every prior step before persisting an account
        # marked connection_status="connected". A staff user can POST straight
        # here after credentials are stored but without a passing connection
        # test; without this guard we would create a "connected" account for an
        # untested provider. Mirror the GET guard and send them back to the
        # earliest incomplete step.
        if not wizard_data.get("component_id"):
            messages.warning(request, _("Please select a provider first."))
            return redirect("payment_providers:wizard_step1")
        if not all(
            [
                wizard_data.get("credentials"),
                wizard_data.get("display_name"),
                wizard_data.get("checkout_mode"),
            ]
        ):
            messages.warning(request, _("Please enter provider credentials first."))
            return redirect("payment_providers:wizard_step3")
        if not wizard_data.get("connection_test_passed"):
            messages.warning(request, _("Please complete the connection test first."))
            return redirect("payment_providers:wizard_step4")

        # Get configuration from POST
        is_active = request.POST.get("is_active") == "on"
        is_default = request.POST.get("is_default") == "on"
        try:
            sort_order = int(request.POST.get("sort_order") or 0)
        except (TypeError, ValueError):
            sort_order = 0

        # Load settings_schema to check field types. This must succeed before we
        # read POST data: an empty schema makes multiselect fields collapse to a
        # single value (request.POST.get instead of getlist), corrupting settings.
        settings_schema = credential_schema = {}
        try:
            component = ComponentRegistry.objects.get(id=wizard_data["component_id"])
            component_path = INTEGRATIONS_DIR / "payment_provider" / component.slug / "current"
            manifest = load_provider_manifest(component_path) if component_path.exists() else None
            settings_schema = manifest.get("settings_schema", {}) if manifest else {}
            credential_schema = manifest.get("credential_schema", {}) if manifest else {}
        except ComponentRegistry.DoesNotExist:
            messages.error(request, _("Provider not found."))
            return redirect("payment_providers:wizard_step1")
        except Exception:
            logger.exception(
                "Failed to load provider manifest for component %s",
                wizard_data.get("component_id"),
            )
            messages.error(
                request,
                _("Could not load the provider configuration. Please try again."),
            )
            return redirect("payment_providers:wizard_step5")

        # Collect advanced settings. Iterate the manifest settings_schema rather
        # than the POST keys: browsers omit unchecked checkboxes from the
        # submission, so a boolean setting (particularly one whose manifest
        # default is true) could never be explicitly disabled. Driving off the
        # schema lets us record every declared field and convert it to its
        # declared type.
        settings = {}
        for setting_name, setting_config in settings_schema.items():
            field_type = setting_config.get("type")
            post_key = f"setting_{setting_name}"

            if field_type == "boolean":
                settings[setting_name] = request.POST.get(post_key) == "on"
            elif field_type == "multiselect":
                settings[setting_name] = request.POST.getlist(post_key)
            elif field_type == "number":
                raw_value = request.POST.get(post_key)
                if raw_value in (None, ""):
                    settings[setting_name] = None
                else:
                    try:
                        settings[setting_name] = int(raw_value)
                    except ValueError:
                        try:
                            settings[setting_name] = float(raw_value)
                        except ValueError:
                            settings[setting_name] = raw_value
            else:
                settings[setting_name] = request.POST.get(post_key)

        try:
            from django.utils import timezone

            component = ComponentRegistry.objects.get(id=wizard_data["component_id"])
            credentials = self.get_saved_credentials()
            values = {
                "display_name": wizard_data["display_name"],
                "credentials_encrypted": encrypt_for_account(credential_schema, credentials),
                "checkout_mode": wizard_data["checkout_mode"],
                "is_active": is_active,
                "is_default": is_default,
                "sort_order": sort_order,
                "connection_status": "connected",
                "connection_error": "",
                "last_tested_at": timezone.now(),
            }

            # PaymentProviderAccount.save() clears the default flag from the
            # owning user's other accounts, so no manual reset is needed here.
            provider_account = self.get_account()
            if provider_account:
                # Orders, refunds and the chosen payment methods stay with the account
                values["settings"] = {**(provider_account.settings or {}), **settings}
                try:
                    before = decrypt_credentials(provider_account.credentials_encrypted or {})
                except ValueError:
                    before = {}
                fields = changed_fields(credential_schema, before, credentials)
                for name, value in values.items():
                    setattr(provider_account, name, value)
                provider_account.save(update_fields=[*values, "updated_at"])
                self.log_change(provider_account, CHANGE, {"changed": {"fields": fields}})
                message = _('Payment provider "%(name)s" was updated.')
            else:
                provider_account = PaymentProviderAccount.objects.create(
                    component=component, user=request.user, settings=settings, **values
                )
                self.log_change(provider_account, ADDITION, {"added": {}})
                message = _('Payment provider "%(name)s" connected successfully!')

            messages.success(request, message % {"name": provider_account.display_name})

            # Immediately sync the provider's available payment methods so the
            # account is usable from checkout on the very next request. Without
            # this, the provider's `available_payment_methods` and
            # `enabled_payment_methods` stay empty (`method_sync_status=pending`)
            # and `PaymentMethodFilter` silently drops the provider from the
            # checkout list — the storefront then renders the
            # "Loading payment options…" state forever with nothing to show.
            #
            # Failures here are non-fatal: the wizard completes either way, the
            # merchant just gets a warning so they know to retry the sync from
            # the provider admin (or `manage.py sync_payment_methods`).
            sync_result = None
            try:
                if hasattr(provider_account, "sync_payment_methods"):
                    sync_result = provider_account.sync_payment_methods()
            except Exception as sync_exc:  # noqa: BLE001 — wide on purpose; we never let this raise.
                sync_result = {"success": False, "message": str(sync_exc)}

            if sync_result and not sync_result.get("success"):
                messages.warning(
                    request,
                    _(
                        "Provider was saved but payment methods could not be "
                        "auto-synced (%(error)s). The provider will not appear at "
                        'checkout until methods are synced — try the "Sync methods" '
                        "action on the provider list."
                    )
                    % {"error": sync_result.get("message", "unknown error")},
                )

            # Clear wizard session data
            self.clear_wizard_data()

            # Redirect to provider list
            return redirect("admin:payment_providers_paymentprovideraccount_changelist")

        except PaymentProviderAccount.DoesNotExist:
            raise
        except Exception as e:
            messages.error(request, _("Error saving provider: %(error)s") % {"error": str(e)})
            return self.get(request)

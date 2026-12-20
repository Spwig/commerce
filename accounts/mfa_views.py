"""
Custom MFA Views

Extends django-allauth MFA views to add trusted device functionality.
"""

from allauth.account import app_settings as account_settings
from allauth.account.stages import LoginStageController
from allauth.mfa import app_settings
from allauth.mfa.base.forms import AuthenticateForm
from allauth.mfa.models import Authenticator
from allauth.mfa.stages import AuthenticateStage
from allauth.mfa.utils import is_mfa_enabled
from allauth.utils import get_form_class
from django.http import HttpResponseRedirect
from django.urls import reverse
from django.views.generic.edit import FormView

from core.models import SiteSettings
from core.services.mfa_session import complete_session_mfa
from core.services.trusted_devices import is_trusted_device, trust_current_device


class TrustedDeviceAuthenticateForm(AuthenticateForm):
    """Extended MFA authenticate form with 'remember this device' option"""

    def __init__(self, *args, **kwargs):
        self.remember_device = kwargs.pop("remember_device", False)
        super().__init__(*args, **kwargs)


class CustomAuthenticateView(FormView):
    """
    Custom MFA authenticate view with trusted device support.

    Extends allauth's AuthenticateView with a "Remember this device" checkbox.
    A browser that already holds a valid trust token for the user signing in
    skips the code prompt; the login stage completes as if the code had been
    entered.
    """

    form_class = AuthenticateForm
    template_name = "mfa/authenticate." + account_settings.TEMPLATE_EXTENSION

    def dispatch(self, request, *args, **kwargs):
        self.stage = LoginStageController.enter(request, AuthenticateStage.key)
        if not self.stage or not is_mfa_enabled(self.stage.login.user, [Authenticator.Type.TOTP]):
            return HttpResponseRedirect(reverse("account_login"))
        if is_trusted_device(request, self.stage.login.user):
            return self.stage.exit()
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        try:
            settings = SiteSettings.get_settings()
            context["allow_trusted_devices"] = settings.allow_trusted_devices
            context["trusted_device_duration"] = settings.trusted_device_duration_days
        except Exception:
            context["allow_trusted_devices"] = False
            context["trusted_device_duration"] = 30
        return context

    def get_form_kwargs(self):
        ret = super().get_form_kwargs()
        ret["user"] = self.stage.login.user
        return ret

    def get_form_class(self):
        return get_form_class(app_settings.FORMS, "authenticate", self.form_class)

    def form_valid(self, form):
        # Performs allauth's MFA authentication (records the "mfa" method in the session)
        form.save()
        # Completes the login
        user = self.stage.login.user
        response = self.stage.exit()
        # Recorded after the login too: signing in over another account's
        # unfinished session flushes it, and the "mfa" record with it.
        if self.request.user.is_authenticated and self.request.user.pk == user.pk:
            complete_session_mfa(self.request)
        if self.request.POST.get("remember_device") == "on":
            trust_current_device(self.request, response, user)
        return response


authenticate = CustomAuthenticateView.as_view()

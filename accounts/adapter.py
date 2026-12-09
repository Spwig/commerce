"""
Custom allauth account adapter.

Provides role-aware login redirect: staff → admin, customers → dashboard.
"""

from allauth.account.adapter import DefaultAccountAdapter
from django.utils.translation import get_language


class SpwigAccountAdapter(DefaultAccountAdapter):
    def get_login_redirect_url(self, request):
        """
        Redirect staff to admin, customers to their account dashboard.
        Uses the active language prefix so the destination matches the
        language the user was browsing in.
        """
        lang = get_language() or "en"
        if request.user.is_staff:
            return f"/{lang}/admin/"
        return f"/{lang}/account/dashboard/"

    def get_signup_redirect_url(self, request):
        """
        Send newly created accounts (email or social sign-up) where a sign-in would.

        allauth's default is settings.LOGIN_REDIRECT_URL, which points at the
        admin for the enterprise SSO flow, so new customers landed on the
        admin login page.
        """
        return self.get_login_redirect_url(request)

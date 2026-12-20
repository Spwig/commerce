"""
Custom allauth account adapter.

Provides role-aware login redirect: staff → admin, customers → dashboard.
Keeps sign-up usernames clear of the prefixes the store reserves for guests.
"""

from allauth.account.adapter import DefaultAccountAdapter
from allauth.account.utils import user_username
from django.utils.translation import get_language

from accounts.services.guest_accounts import reserved_username_prefix, validate_unreserved_username
from core.client_ip import client_ip


class SpwigAccountAdapter(DefaultAccountAdapter):
    def clean_username(self, username, shallow=False):
        """
        Refuse usernames starting with a prefix the store keeps for its own accounts.

        allauth builds a sign-up's username from the name or the email address
        (guest_bob@example.com would give "guest_bob") and skips any candidate
        this refuses, so the customer still gets an account, just not a guest_ name.
        """
        validate_unreserved_username(username)
        return super().clean_username(username, shallow=shallow)

    def get_client_ip(self, request):
        """
        The visitor's address for allauth's sign-in and email limits (core.client_ip).

        allauth's own takes the first X-Forwarded-For entry, which the visitor writes, so
        every made-up value was a fresh allowance.
        """
        return client_ip(request) or ""

    def populate_username(self, request, user):
        """Fill in the username, never with one a social login supplied that is reserved."""
        if reserved_username_prefix(user_username(user)):
            user_username(user, "")
        super().populate_username(request, user)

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

"""Links that let a guest, who has no password, see their orders or create an account."""

from django.contrib.auth.tokens import default_token_generator
from django.urls import reverse
from django.utils import translation
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode


def guest_path(user, view_name: str, language: str) -> str:
    """
    Return the path of a page that opens with a token instead of a password.

    Only ever send it to the guest's email address: whoever has it sees their orders.

    Args:
        user: The guest
        view_name: "activate_guest_account" or "guest_orders_view"
        language: Language of the page
    """
    kwargs = {
        "uidb64": urlsafe_base64_encode(force_bytes(user.pk)),
        "token": default_token_generator.make_token(user),
    }
    with translation.override(language):
        return reverse(f"accounts:{view_name}", kwargs=kwargs)

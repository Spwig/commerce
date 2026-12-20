"""Signal receivers of the accounts app."""

from allauth.account.models import EmailAddress
from django.db.models.signals import post_save
from django.dispatch import receiver

from .services.email_ownership import note_email_confirmed


@receiver(post_save, sender=EmailAddress, dispatch_uid="accounts_email_address_confirmed")
def email_address_saved(sender, instance, **kwargs):
    """Mark the customer as changed when one of their email addresses is saved as confirmed."""
    if instance.verified and instance.user_id:
        note_email_confirmed(instance.user_id)

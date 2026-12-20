from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class PaymentProvidersConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "payment_providers"
    verbose_name = _("Payment Providers")

    def ready(self):
        from payment_providers.stripe_api import pin_stripe_api_version

        pin_stripe_api_version()

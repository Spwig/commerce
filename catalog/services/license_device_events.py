"""
Tell the merchant's systems when a licence key gains or loses a device.

Used by every path that activates or deactivates a key on a device (the public
licence API and the customer account), so webhook subscribers and external
licence providers see every change. Call these after the change commits
(transaction.on_commit), and only for a device newly active or just
deactivated, never for a repeat activation.
"""

import logging

from .license_sync import LicenseProviderService
from .webhook_dispatcher import LicenseWebhookDispatcher, LicenseWebhookEvents

logger = logging.getLogger(__name__)


def announce_device_activated(license_key, activation, device_identifier, device_info):
    """Send the activation webhook and sync the new device to external licence providers."""
    try:
        LicenseWebhookDispatcher.dispatch(
            LicenseWebhookEvents.LICENSE_ACTIVATED, license_key, activation=activation
        )
    except Exception as e:
        logger.exception(f"Error dispatching license activation webhook: {e}")

    try:
        for adapter in _provider_adapters(license_key, sync_on_activation=True):
            if hasattr(adapter, "activate_device"):
                adapter.activate_device(license_key, device_identifier, device_info)
    except Exception as e:
        logger.exception(f"Error syncing activation to external providers: {e}")


def announce_device_deactivated(license_key, activation, device_identifier):
    """Send the deactivation webhook and sync the freed device to external licence providers."""
    try:
        LicenseWebhookDispatcher.dispatch(
            LicenseWebhookEvents.LICENSE_DEACTIVATED, license_key, activation=activation
        )
    except Exception as e:
        logger.exception(f"Error dispatching license deactivation webhook: {e}")

    try:
        for adapter in _provider_adapters(license_key, sync_on_deactivation=True):
            if hasattr(adapter, "deactivate_device"):
                adapter.deactivate_device(license_key, device_identifier)
    except Exception as e:
        logger.exception(f"Error syncing deactivation to external providers: {e}")


def _provider_adapters(license_key, **sync_flag):
    """Adapters of the active providers set to sync this event and mapped to this key's product."""
    from catalog.models import LicenseProvider

    for provider in LicenseProvider.objects.filter(is_active=True, **sync_flag):
        if license_key.order_item:
            product_id_str = str(license_key.order_item.product_id)
            if provider.product_mapping and product_id_str not in provider.product_mapping:
                continue
        yield LicenseProviderService(provider).adapter

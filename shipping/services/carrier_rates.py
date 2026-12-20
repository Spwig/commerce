"""
Prices of real-time carrier shipping methods.

A shipping method of the "real-time carrier rates" type costs what its carrier quotes for
the cart: the carrier's rate for the method's service, from the store's connected shipping
provider account for that carrier. Up to 1.9.1 it cost a placeholder of 0, so customers
could choose free shipping.

A method that can't be priced is not offered, and can't be chosen or kept at checkout:
no provider account for its carrier, parcels the carrier can't be asked about (products
without weight and dimensions), a lookup that fails, or no rate for its service. Its price
never falls back to 0.

Quotes are kept for a few minutes per method, provider account, origin, destination,
parcels and currency, so the price shown with the method is the price charged, and the
checkout's many recalculations don't each call the carrier.
"""

import hashlib
import json
import logging
from decimal import Decimal, InvalidOperation

from django.core.cache import cache
from django.utils.translation import gettext_lazy as _
from djmoney.money import Money

logger = logging.getLogger(__name__)

# How long a quote is kept, and how long a failed lookup is (so a carrier that is down
# isn't asked again by every recalculation, and is asked again soon)
QUOTE_SECONDS = 15 * 60
FAILURE_SECONDS = 60

_ADDRESS_FIELDS = ("country", "postal_code", "state", "city", "address1", "address2")


class CarrierRateUnavailable(ValueError):
    """A real-time carrier method has no rate for this cart: it is not offered."""


def carrier_account_for(shipping_method):
    """Return the active shipping provider account for a method's carrier, or None."""
    from shipping.models import ProviderAccount

    if not shipping_method.carrier:
        return None
    return (
        ProviderAccount.objects.filter(component__slug=shipping_method.carrier, is_active=True)
        .select_related("component")
        .order_by("-is_default", "pk")
        .first()
    )


def _address_dict(address) -> dict[str, str]:
    """An address (model or checkout dict) in the form shipping providers take."""

    def field(name):
        if address is None:
            return ""
        if isinstance(address, dict):
            return str(address.get(name) or "")
        return str(getattr(address, name, "") or "")

    return {name: field(name) for name in _ADDRESS_FIELDS}


def _cache_key(shipping_method, account, origin, destination, parcels, currency) -> str:
    request = json.dumps(
        [
            shipping_method.pk,
            shipping_method.carrier,
            shipping_method.carrier_service_code,
            str(account.pk),
            origin,
            destination,
            parcels,
            str(currency),
        ],
        sort_keys=True,
        default=str,
    )
    return "carrier_rate:" + hashlib.sha256(request.encode("utf-8")).hexdigest()


def _pick_rate(rates, service_code: str):
    """The rate for the method's service, or the cheapest one if it names none."""
    priced = []
    for rate in rates or []:
        try:
            amount = Decimal(str(rate.get("rate")))
        except (InvalidOperation, TypeError, ValueError, AttributeError):
            continue
        if not amount.is_finite() or amount <= 0 or not rate.get("currency"):
            continue  # a missing price is not a free one
        if service_code and str(rate.get("service_code", "")).lower() != service_code.lower():
            continue
        priced.append((amount, str(rate["currency"])))
    if not priced:
        return None
    return min(priced, key=lambda pair: pair[0])


def _lookup(shipping_method, account, origin, destination, parcels, currency) -> Money:
    """Ask the carrier for its rate and return it in ``currency``. Raises if there is none."""
    from shipping.services.rate_service import RateService

    try:
        rates = RateService.get_rates(
            provider_account=account,
            origin=origin,
            destination=destination,
            parcels=parcels,
            options={},
        )
    except Exception as e:
        logger.warning(
            "Carrier rate lookup failed for shipping method %s: %s", shipping_method.pk, e
        )
        raise CarrierRateUnavailable(_("The carrier did not quote a rate.")) from e

    picked = _pick_rate(rates, shipping_method.carrier_service_code)
    if picked is None:
        raise CarrierRateUnavailable(_("The carrier has no rate for this service."))
    amount, rate_currency = picked
    if rate_currency != str(currency):
        try:
            from exchange_rates.services.exchange_service import ExchangeRateService

            amount = Decimal(ExchangeRateService().convert(amount, rate_currency, str(currency)))
        except Exception as e:
            raise CarrierRateUnavailable(_("The carrier's rate could not be converted.")) from e
    amount = amount.quantize(Decimal("0.01"))
    if amount <= 0:
        raise CarrierRateUnavailable(_("The carrier did not quote a rate."))
    return Money(amount, str(currency))


def quote_carrier_rate(shipping_method, cart, address, currency) -> Money:
    """Price a real-time carrier shipping method for a cart, from its carrier's rates.

    Returns the rate in ``currency``. Raises CarrierRateUnavailable when there is none;
    never returns a placeholder.
    """
    account = carrier_account_for(shipping_method)
    if account is None:
        raise CarrierRateUnavailable(_("No shipping provider is connected for this carrier."))
    destination = _address_dict(address)
    if not destination["country"]:
        raise CarrierRateUnavailable(_("A delivery address is needed for this rate."))
    parcels = cart.get_shipping_parcels()
    if not parcels:
        raise CarrierRateUnavailable(_("The items have no weight and size to quote."))

    from shipping.services.rate_service import get_origin_address

    origin = get_origin_address(destination["country"])
    key = _cache_key(shipping_method, account, origin, destination, parcels, currency)
    kept = cache.get(key)
    if kept is not None:
        if kept.get("unavailable"):
            raise CarrierRateUnavailable(kept["unavailable"])
        return Money(Decimal(kept["amount"]), kept["currency"])

    try:
        rate = _lookup(shipping_method, account, origin, destination, parcels, currency)
    except CarrierRateUnavailable as e:
        cache.set(key, {"unavailable": str(e)}, FAILURE_SECONDS)
        raise
    cache.set(key, {"amount": str(rate.amount), "currency": str(rate.currency)}, QUOTE_SECONDS)
    return rate


def carrier_rate_refusal(shipping_method, cart, address) -> str | None:
    """Say why a chosen shipping method can't be charged for, or None if it can.

    Only real-time carrier methods can lack a price: the checkout re-check refuses one
    whose carrier has no rate for the cart.
    """
    if shipping_method is None or shipping_method.method_type != "real_time":
        return None
    from shipping.services.rule_service import ShippingPromotionService

    try:
        quote_carrier_rate(
            shipping_method,
            cart,
            address,
            ShippingPromotionService._resolve_currency(shipping_method),
        )
    except CarrierRateUnavailable:
        return unpriced_method_message(shipping_method)
    return None


def unpriced_method_message(shipping_method) -> str:
    """The message a customer gets for a shipping method that can't be priced."""
    return str(
        _("%(method)s can't be priced right now. Please choose another shipping method.")
        % {"method": shipping_method.name}
    )

"""
Custom throttling classes for API rate limiting.

Implements comprehensive rate limiting to prevent abuse of public endpoints.
"""

from rest_framework.permissions import SAFE_METHODS
from rest_framework.throttling import AnonRateThrottle, SimpleRateThrottle, UserRateThrottle

from core.client_ip import client_ip


class ClientIPThrottleMixin:
    """
    Count a throttle per visitor address from core.client_ip, never per X-Forwarded-For.

    REST_FRAMEWORK["NUM_PROXIES"] = 0 already makes DRF's own get_ident() return REMOTE_ADDR.
    Throttles that guard sign-in and code guessing say so themselves, so that a later change to
    that setting can't hand every made-up header a fresh allowance again.
    """

    def get_ident(self, request):
        return client_ip(request) or ""


class BurstRateThrottle(AnonRateThrottle):
    """
    Allows short bursts of requests from anonymous users.
    Used for endpoints that should allow quick successive calls but prevent sustained abuse.
    """

    scope = "burst"


class SustainedRateThrottle(AnonRateThrottle):
    """
    Limits sustained request rate from anonymous users.
    Used in combination with burst throttle for comprehensive protection.
    """

    scope = "sustained"


class ShoppingBurstThrottle(AnonRateThrottle):
    """
    Limits a guest's cart and checkout requests in a minute.

    People behind one address share a limit: an office, a club, a mobile network. Paying
    alone takes about 30 requests a minute while the page waits for the payment, so with
    the general limit a second guest on the same Wi-Fi could be refused at checkout.
    """

    scope = "shopping_burst"


class ShoppingSustainedThrottle(AnonRateThrottle):
    """Limits a guest's cart and checkout requests in an hour. See ShoppingBurstThrottle."""

    scope = "shopping_sustained"


SHOPPING_THROTTLES = [ShoppingBurstThrottle, ShoppingSustainedThrottle]


class CheckoutActionBurstThrottle(AnonRateThrottle):
    """
    Limits how often a guest can enter a code, place an order or start a payment in a minute.

    Such requests can be used to try out codes and stolen cards. They are counted on their
    own, so that people who only look at pages can't use up what a customer needs to pay.
    """

    scope = "checkout_action_burst"


class CheckoutActionSustainedThrottle(AnonRateThrottle):
    """The same limit for an hour. See CheckoutActionBurstThrottle."""

    scope = "checkout_action_sustained"


CHECKOUT_ACTION_THROTTLES = [CheckoutActionBurstThrottle, CheckoutActionSustainedThrottle]


class ShoppingThrottleMixin:
    """
    Give a viewset the limits for shopping.

    Actions in ``limited_actions`` have lower limits: those that tell whether a voucher or
    gift card code exists, or that create something.
    """

    limited_actions = ()

    def get_throttles(self):
        limited = self.action in self.limited_actions
        throttles = CHECKOUT_ACTION_THROTTLES if limited else SHOPPING_THROTTLES
        return [throttle() for throttle in throttles]


class BrowsingBurstThrottle(AnonRateThrottle):
    """
    Limits how much of the catalog a guest can read in a minute.

    People behind one address share it, as in ShoppingBurstThrottle. A headless storefront
    makes several requests for each page, and search suggestions one for each key pressed.
    """

    scope = "browsing_burst"


class BrowsingSustainedThrottle(AnonRateThrottle):
    """Limits how much of the catalog a guest can read in an hour."""

    scope = "browsing_sustained"


BROWSING_THROTTLES = [BrowsingBurstThrottle, BrowsingSustainedThrottle]


class BrowsingThrottleMixin:
    """Give a view the limits for browsing when it is read. Writing keeps its own limits."""

    def get_throttles(self):
        if self.request.method in SAFE_METHODS:
            return [throttle() for throttle in BROWSING_THROTTLES]
        return super().get_throttles()


class PublicWriteThrottle(AnonRateThrottle):
    """
    Strict rate limiting for public write operations.
    Prevents spam and abuse of endpoints that create/modify data without authentication.
    """

    scope = "public_write"


class VoucherValidationThrottle(ClientIPThrottleMixin, UserRateThrottle):
    """
    Very strict rate limiting for voucher validation.
    Prevents brute-force enumeration of valid voucher codes.
    Applies to authenticated users (10 requests/minute).
    """

    scope = "voucher_validation"


class GiftCardBalanceAnonThrottle(ClientIPThrottleMixin, AnonRateThrottle):
    """
    Strict rate limiting for anonymous gift card balance checks.

    The balance endpoint is deliberately public — a gift card is a bearer
    instrument and the recipient usually has no account — which makes it an
    oracle: a valid code returns 200 with a balance, an invalid one 404. Without
    a throttle it is a stored-value enumeration surface.

    Anonymous *and* authenticated variants both apply, because authenticating
    must not be a way to get a laxer limit on the same oracle.
    """

    scope = "gift_card_balance_anon"


class GiftCardBalanceUserThrottle(ClientIPThrottleMixin, UserRateThrottle):
    """
    Rate limiting for authenticated gift card balance checks.

    Companion to :class:`GiftCardBalanceAnonThrottle` — see its docstring.
    """

    scope = "gift_card_balance_user"


class ReferralTrackingThrottle(AnonRateThrottle):
    """
    Rate limiting for referral click tracking.
    Prevents token enumeration and fake click generation.
    """

    scope = "referral_tracking"


class SocialTrackingThrottle(AnonRateThrottle):
    """
    Rate limiting for social sharing tracking.
    Prevents spam and database pollution from automated bots.
    """

    scope = "social_tracking"


class AnonymousSocialTrackingThrottle(AnonRateThrottle):
    """
    Strict rate limiting for the anonymous social share tracking endpoint.

    The anonymous variant of share tracking is a public write endpoint
    available to guest visitors (unauthenticated headless frontends). It
    creates database rows without any user linkage, so it's a bigger spam
    target than the authenticated variant. Keep this rate low.
    """

    scope = "social_tracking_anonymous"


class GeoIPThrottle(AnonRateThrottle):
    """
    Rate limiting for GeoIP resolution.
    Prevents abuse as a free IP lookup service.
    """

    scope = "geoip"


class AuthenticatedUserThrottle(UserRateThrottle):
    """
    Rate limiting for authenticated users.
    More permissive than anonymous throttles but still prevents abuse.
    """

    scope = "user"


class AuthenticatedBurstThrottle(UserRateThrottle):
    """
    Burst rate for authenticated users.
    Allows quick successive operations for normal user behavior.
    """

    scope = "user_burst"


class MarketplaceCheckoutThrottle(AnonRateThrottle):
    """
    Strict rate limiting for marketplace checkout.
    Prevents abuse of financial operations (user creation, payment intent creation).
    Each request creates database records and calls external APIs.
    """

    scope = "marketplace_checkout"


class MarketplaceStatusThrottle(AnonRateThrottle):
    """
    Rate limiting for marketplace payment status polling.
    Prevents enumeration and excessive polling.
    """

    scope = "marketplace_status"


class POSAuthThrottle(ClientIPThrottleMixin, AnonRateThrottle):
    """
    Rate limiting for POS login attempts.
    Prevents brute-force password attacks on POS terminals.
    """

    scope = "pos_auth"


class POSPINThrottle(ClientIPThrottleMixin, UserRateThrottle):
    """
    Rate limiting for POS PIN verification attempts.
    Prevents brute-force of 4-6 digit manager/cashier PINs.
    """

    scope = "pos_pin"


# Wrong PINs are also limited per hour, counting only wrong ones: see pos_api.pin_limits
PIN_THROTTLES = [POSPINThrottle]


class HostingWebhookThrottle(AnonRateThrottle):
    """
    Rate limiting for hosting provisioning webhooks from the update server.
    Prevents excessive email generation if the API key is compromised.
    """

    scope = "hosting_webhook"


class AgenticCheckoutThrottle(AnonRateThrottle):
    """
    Rate limiting for agentic UCP checkout create/update reads.

    The agentic binding has its own signature-based limiter, but that only
    counts SIGNED requests; an unverified-checkout caller is never counted by
    it. This IP throttle bounds cart/session creation regardless. Keyed on IP
    (the views run with no DRF auth), so it applies to signed agents too.
    """

    scope = "agentic_checkout"


class AgenticPaymentThrottle(AnonRateThrottle):
    """
    Strict rate limiting for agentic checkout COMPLETION.

    Completion submits an attacker-controlled payment credential to the gateway
    on every call, so it is a card-testing / payment-brute-force surface and
    gets a much tighter limit than the read/create operations.
    """

    scope = "agentic_checkout_pay"


class RemoteAddrRateThrottle(ClientIPThrottleMixin, SimpleRateThrottle):
    """
    Counts every request, signed in or not, per visitor address (core.client_ip).

    The address is the one ClientIPMiddleware worked out, never X-Forwarded-For,
    which whoever sends the request writes, so a caller could otherwise start a
    fresh count with every request.
    """

    def get_cache_key(self, request, view):
        return self.cache_format % {
            "scope": self.scope,
            "ident": self.get_ident(request),
        }


class LicenseCheckBurstThrottle(RemoteAddrRateThrottle):
    """Per-minute limit on checking a licence key (validate, info).

    Higher than activation: an office of many seats behind one address checks
    its keys at the start of the day.
    """

    scope = "license_check_burst"


class LicenseCheckSustainedThrottle(RemoteAddrRateThrottle):
    """Per-hour limit on checking a licence key; slows guessing keys."""

    scope = "license_check_sustained"


class LicenseDeviceBurstThrottle(RemoteAddrRateThrottle):
    """Per-minute limit on activating and deactivating a licence key on a device."""

    scope = "license_device_burst"


class LicenseDeviceSustainedThrottle(RemoteAddrRateThrottle):
    """Per-hour limit on activating and deactivating a licence key on a device."""

    scope = "license_device_sustained"

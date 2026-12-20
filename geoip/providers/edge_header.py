"""
Edge Header Provider - Reads location from CDN headers
"""

import ipaddress
import logging
from typing import Any

from django.conf import settings

from core.client_ip import cloudflare_edge_ip

from .base import GeoIPProviderBase

logger = logging.getLogger(__name__)

# Cloudflare emits CF-IPCountry: T1 to flag Tor exit nodes. It is not an ISO
# 3166-1 country code, so it must be treated only as a Tor indicator and never
# stored as a geographic country.
TOR_COUNTRY_MARKER = "T1"


class EdgeHeaderProvider(GeoIPProviderBase):
    """
    Provider that reads location data from CDN edge headers
    Supports Cloudflare, Fastly, AWS CloudFront, etc.
    """

    # Known CDN headers that contain country information
    COUNTRY_HEADERS = [
        "CF-IPCountry",  # Cloudflare
        "CloudFront-Viewer-Country",  # AWS CloudFront
        "X-Country-Code",  # Generic
        "X-GeoIP-Country",  # Nginx GeoIP module
        "X-Real-Country",  # Custom
        "Fastly-Client-Country",  # Fastly
        "X-Akamai-Country-Code",  # Akamai
    ]

    REGION_HEADERS = [
        "CloudFront-Viewer-Country-Region",  # AWS CloudFront
        "X-GeoIP-Region",  # Nginx GeoIP module
        "CF-Region",  # Cloudflare (if configured)
    ]

    CITY_HEADERS = [
        "CloudFront-Viewer-City",  # AWS CloudFront
        "X-GeoIP-City",  # Nginx GeoIP module
        "CF-City",  # Cloudflare (if configured)
    ]

    def __init__(self, config: dict[str, Any] = None):
        super().__init__(config)
        self.request = None  # Will be set by middleware
        config = config or {}
        self.trusted_headers = config.get("trusted_headers", self.COUNTRY_HEADERS)
        # Only requests whose immediate peer matches one of these proxy/CDN
        # ranges may have their edge headers trusted. Entries may be single
        # addresses or CIDR ranges; defaults to settings.TRUSTED_PROXIES.
        self.trusted_proxies = self._parse_networks(
            config.get("trusted_proxies", getattr(settings, "TRUSTED_PROXIES", ()))
        )

    def initialize(self) -> bool:
        """
        No initialization needed for header provider
        """
        self._initialized = True
        return True

    def is_available(self) -> bool:
        """
        Available if we have a request object to read headers from
        """
        return self.request is not None

    def set_request(self, request):
        """
        Set the current request object

        Args:
            request: Django request object
        """
        self.request = request

    def lookup(self, ip: str) -> dict[str, Any] | None:
        """
        Read location from request headers

        Args:
            ip: IP address (not used, but kept for interface compatibility)

        Returns:
            Location data from headers
        """
        if not self.request:
            logger.debug("No request object available for header lookup")
            return None

        # A direct client can forge CDN headers, so only trust them when the
        # immediate peer is a configured trusted proxy/CDN.
        if not self._is_trusted_peer():
            logger.debug("Request peer is not a trusted proxy; ignoring edge headers")
            return None

        result = {}

        # Try to get country from configured trusted headers. The Tor marker
        # (T1) is not a real country code, so it is excluded here and handled
        # solely as the Tor indicator below.
        country = self._get_header_value(self.trusted_headers)
        if country and country != TOR_COUNTRY_MARKER:
            result["country_code"] = country

        # Try to get region
        region = self._get_header_value(self.REGION_HEADERS)
        if region:
            result["region_code"] = region

        # Try to get city
        city = self._get_header_value(self.CITY_HEADERS)
        if city:
            result["city_name"] = city

        # Check for IP type headers
        if self._get_header_value(["CF-IPCountry"]) == TOR_COUNTRY_MARKER:
            result["is_tor"] = True

        # Check for mobile headers
        mobile_header = self._get_header_value(["CloudFront-Is-Mobile-Viewer", "CF-Device-Type"])
        if mobile_header in ["true", "mobile"]:
            result["is_mobile"] = True

        if not result:
            logger.debug("No geo headers found in request")
            return None

        # Add metadata
        result["source"] = "edge_header"

        logger.debug(f"Edge header lookup result: {result}")
        return self.format_response(result)

    @staticmethod
    def _parse_networks(values) -> list:
        """
        Parse trusted proxy/CDN entries into ip_network objects

        Args:
            values: Iterable of address or CIDR strings

        Returns:
            List of ip_network objects (invalid entries are skipped)
        """
        networks = []
        for value in values or ():
            try:
                networks.append(ipaddress.ip_network(value, strict=False))
            except ValueError:
                logger.warning("Ignoring invalid trusted proxy entry: %r", value)
        return networks

    def _is_trusted_peer(self) -> bool:
        """
        Check whether the immediate request peer is a trusted proxy/CDN

        Returns:
            True only when the address the request came through falls within
            a configured trusted range. That is the Cloudflare address when the
            store is behind Cloudflare (REMOTE_ADDR is then the visitor), and
            REMOTE_ADDR otherwise.
        """
        if not self.request or not self.trusted_proxies:
            return False
        peer = cloudflare_edge_ip(self.request) or self.request.META.get("REMOTE_ADDR", "")
        try:
            peer = ipaddress.ip_address(peer)
        except ValueError:
            return False
        return any(peer in network for network in self.trusted_proxies)

    def _get_header_value(self, headers: list) -> str | None:
        """
        Get first available header value

        Args:
            headers: List of header names to check

        Returns:
            Header value or None
        """
        if not self.request:
            return None

        for header in headers:
            # Try both META format and direct header format
            meta_key = f"HTTP_{header.upper().replace('-', '_')}"
            value = self.request.META.get(meta_key)

            if value and value != "XX":  # XX often means unknown
                return value

            # Also try direct header access (for some frameworks)
            if hasattr(self.request, "headers"):
                value = self.request.headers.get(header)
                if value and value != "XX":
                    return value

        return None

    def get_all_headers(self) -> dict[str, str]:
        """
        Get all geo-related headers for debugging

        Returns:
            Dictionary of header name to value
        """
        if not self.request:
            return {}

        headers = {}
        all_headers = self.COUNTRY_HEADERS + self.REGION_HEADERS + self.CITY_HEADERS

        for header in all_headers:
            value = self._get_header_value([header])
            if value:
                headers[header] = value

        return headers

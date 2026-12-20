"""
IP utility functions for GeoIP
"""

import ipaddress
import logging

from core.client_ip import client_ip

logger = logging.getLogger(__name__)


def get_client_ip(request) -> str | None:
    """
    The visitor's IP address, or None: the one core.client_ip works out.

    Cloudflare's CF-Connecting-IP counts only when the store is behind
    Cloudflare and the request came from Cloudflare (SPWIG_BEHIND_CLOUDFLARE).
    No other header is read: whoever sends the request writes them, and the
    AI-shopping limiter and GeoIP lookups use this address.
    """
    return client_ip(request)


def is_valid_ip(ip: str) -> bool:
    """
    Check if IP address is valid

    Args:
        ip: IP address string

    Returns:
        True if valid, False otherwise
    """
    if not ip:
        return False

    try:
        ipaddress.ip_address(ip)
        return True
    except ValueError:
        return False


def is_private_ip(ip: str) -> bool:
    """
    Check if IP address is private/internal

    Args:
        ip: IP address string

    Returns:
        True if private, False otherwise
    """
    try:
        addr = ipaddress.ip_address(ip)
        return addr.is_private or addr.is_loopback or addr.is_link_local
    except ValueError:
        return False


def get_ip_prefix(ip: str, ipv4_prefix_length: int = 24, ipv6_prefix_length: int = 48) -> str:
    """
    Get IP prefix for caching

    Args:
        ip: IP address
        ipv4_prefix_length: Prefix length for IPv4 (default /24)
        ipv6_prefix_length: Prefix length for IPv6 (default /48)

    Returns:
        IP prefix string
    """
    try:
        addr = ipaddress.ip_address(ip)
        if addr.version == 4:
            network = ipaddress.ip_network(f"{ip}/{ipv4_prefix_length}", strict=False)
        else:
            network = ipaddress.ip_network(f"{ip}/{ipv6_prefix_length}", strict=False)
        return str(network)
    except Exception as e:
        logger.warning(f"Failed to get IP prefix for {ip}: {e}")
        return ip


def anonymize_ip(ip: str) -> str:
    """
    Anonymize IP address for privacy

    Args:
        ip: IP address

    Returns:
        Anonymized IP address
    """
    try:
        addr = ipaddress.ip_address(ip)
        if addr.version == 4:
            # Zero out last octet
            parts = str(addr).split(".")
            parts[3] = "0"
            return ".".join(parts)
        else:
            # Zero out last 80 bits for IPv6
            network = ipaddress.ip_network(f"{ip}/48", strict=False)
            return str(network.network_address)
    except Exception as e:
        logger.error(f"Failed to anonymize IP {ip}: {e}")
        return ip


def ip_to_int(ip: str) -> int:
    """
    Convert IP address to integer

    Args:
        ip: IP address

    Returns:
        Integer representation of IP
    """
    try:
        return int(ipaddress.ip_address(ip))
    except ValueError:
        return 0


def int_to_ip(ip_int: int, version: int = 4) -> str:
    """
    Convert integer to IP address

    Args:
        ip_int: Integer representation of IP
        version: IP version (4 or 6)

    Returns:
        IP address string
    """
    try:
        if version == 4:
            return str(ipaddress.IPv4Address(ip_int))
        else:
            return str(ipaddress.IPv6Address(ip_int))
    except ValueError:
        return ""


def is_in_range(ip: str, ip_range: str) -> bool:
    """
    Check if IP is in a given range

    Args:
        ip: IP address
        ip_range: IP range in CIDR notation

    Returns:
        True if IP is in range, False otherwise
    """
    try:
        addr = ipaddress.ip_address(ip)
        network = ipaddress.ip_network(ip_range, strict=False)
        return addr in network
    except ValueError:
        return False


def get_ip_version(ip: str) -> int:
    """
    Get IP version (4 or 6)

    Args:
        ip: IP address

    Returns:
        4 for IPv4, 6 for IPv6, 0 for invalid
    """
    try:
        return ipaddress.ip_address(ip).version
    except ValueError:
        return 0

"""
Behind nginx, the app must see each visitor's own IP address, and not one they chose.

nginx runs in its own container, so without ClientIPMiddleware every visitor has
nginx's address and per-IP limits (admin sign-in: 5 a minute) are one limit for
everyone. The address must come from X-Real-IP, which nginx overwrites; visitors
can put anything in X-Forwarded-For.
"""

import re
from pathlib import Path

import pytest
from django.conf import settings
from django.http import HttpResponse
from django.test import RequestFactory

from core.middleware.client_ip import ClientIPMiddleware

NGINX = "172.18.0.5"  # a container on a Docker bridge network
DOCKER_GATEWAY = "172.18.0.1"  # what nginx sees for visitors Docker relays itself
VISITOR = "203.0.113.9"
SPOOFED = "198.51.100.77"


def _remote_addr(peer, **headers):
    seen = {}

    def view(request):
        seen["ip"] = request.META["REMOTE_ADDR"]
        return HttpResponse()

    ClientIPMiddleware(view)(RequestFactory().get("/", REMOTE_ADDR=peer, **headers))
    return seen["ip"]


@pytest.mark.parametrize(
    "peer,real_ip,forwarded_for,expected",
    [
        (NGINX, VISITOR, VISITOR, VISITOR),
        (f"::ffff:{NGINX}", VISITOR, VISITOR, VISITOR),
        (NGINX, "2001:db8::7", "2001:db8::7", "2001:db8::7"),
        (NGINX, VISITOR, f"{SPOOFED}, {VISITOR}", VISITOR),
        # Docker relays the visitor, so nginx only sees the gateway: a shared
        # address, but never the one the visitor put in X-Forwarded-For.
        (NGINX, DOCKER_GATEWAY, f"{SPOOFED}, {DOCKER_GATEWAY}", DOCKER_GATEWAY),
        # Not from a trusted proxy: headers are ignored.
        (VISITOR, SPOOFED, SPOOFED, VISITOR),
        # Nothing usable in the header: keep the address the request came from.
        (NGINX, "not-an-ip", SPOOFED, NGINX),
        (NGINX, "", SPOOFED, NGINX),
    ],
)
def test_remote_addr_is_the_address_nginx_saw(peer, real_ip, forwarded_for, expected):
    assert (
        _remote_addr(peer, HTTP_X_REAL_IP=real_ip, HTTP_X_FORWARDED_FOR=forwarded_for) == expected
    )


def test_client_ip_is_set_before_anything_reads_it():
    order = settings.MIDDLEWARE
    ours = order.index("core.middleware.client_ip.ClientIPMiddleware")
    assert order[:ours] == [  # neither of these looks at the visitor's address
        "core.middleware.subpath.SubpathMiddleware",
        "django.middleware.security.SecurityMiddleware",
    ]


@pytest.mark.parametrize(
    "config",
    [
        "nginx.conf",
        "nginx/default.conf",
        "deploy/bundle/nginx/default.conf",
        "deploy/nginx/sidecar.conf",
        "deploy/nginx/subpath.conf",
        "domain_ssl/services/nginx_service.py",
    ],
)
def test_shipped_nginx_configs_overwrite_x_real_ip(config):
    """The middleware is only safe if nginx replaces a visitor's own X-Real-IP."""
    path = Path(settings.BASE_DIR) / config
    if not path.exists():
        pytest.skip(f"{config} is not part of this checkout")
    text = path.read_text()
    routes = re.split(r"\n\s*location\s+", text)[1:]
    app_routes = [r for r in routes if re.match(r"/\s*\{", r) and "proxy_pass" in r]
    assert app_routes, "no 'location /' block found"
    for route in app_routes:
        if config.endswith(".py"):  # generated: the shared helper writes the header lines
            from domain_ssl.services.nginx_service import _visitor_address_headers

            assert "_visitor_address_headers(" in route
            assert "X-Real-IP $remote_addr" in _visitor_address_headers()
        else:
            assert "X-Real-IP $remote_addr" in route

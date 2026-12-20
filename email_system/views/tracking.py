"""
Email Tracking Views
Handles open and click tracking endpoints
"""

import logging
from urllib.parse import urlsplit

from django.http import Http404, HttpResponse, HttpResponseRedirect
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET
from django_ratelimit.core import is_ratelimited

from core.client_ip import client_ip
from email_system.confidential import may_count_clicks
from email_system.models import EmailEvent, EmailOutbox
from email_system.services.tracking_service import TrackingService

logger = logging.getLogger(__name__)

# 1x1 transparent GIF pixel
TRACKING_PIXEL = (
    b"\x47\x49\x46\x38\x39\x61\x01\x00\x01\x00\x80\x00\x00\xff\xff\xff"
    b"\x00\x00\x00\x21\xf9\x04\x01\x00\x00\x00\x00\x2c\x00\x00\x00\x00"
    b"\x01\x00\x01\x00\x00\x02\x02\x44\x01\x00\x3b"
)


@require_GET
@csrf_exempt
def track_open(request, tracking_id):
    """
    Track email open event via tracking pixel

    Returns 1x1 transparent GIF image
    """
    try:
        # Parse tracking ID to get email_outbox_id
        tracking_service = TrackingService()
        email_outbox_id = tracking_service.parse_tracking_id(tracking_id)

        if not email_outbox_id:
            logger.warning(f"Invalid tracking ID format: {tracking_id}")
            return _return_pixel()

        # Get email outbox entry
        try:
            email_outbox = EmailOutbox.objects.get(id=email_outbox_id)
        except EmailOutbox.DoesNotExist:
            logger.warning(f"Email outbox not found: {email_outbox_id}")
            return _return_pixel()

        # Check if already tracked (avoid duplicate opens)
        existing_open = EmailEvent.objects.filter(email=email_outbox, event_type="opened").first()

        if not existing_open:
            # Record open event
            EmailEvent.objects.create(
                email=email_outbox,
                event_type="opened",
                occurred_at=timezone.now(),
                user_agent=request.META.get("HTTP_USER_AGENT", ""),
                ip_address=_get_client_ip(request),
            )

            logger.info(f"Email opened: outbox_id={email_outbox_id}, to={email_outbox.to_email}")

    except Exception as e:
        logger.error(f"Error tracking email open: {e}", exc_info=True)

    # Always return pixel (even on error)
    return _return_pixel()


@require_GET
@csrf_exempt
def track_click(request, tracking_id):
    """
    Track email link click event and redirect to original URL

    Only a link the store wrapped in that email leads off the store: the signature on the
    link shows it, or, for an email sent before links were signed, the stored email
    contains it. Any other address leads only to a page of the store, and is not counted.

    Query params:
        url: Original URL to redirect to
        s: Signature of the tracking id and the URL
    """
    # Decoded once, as the wrapper quoted it once: what is checked is what is opened
    original_url = request.GET.get("url")

    if not original_url:
        logger.warning("Click tracking missing URL parameter")
        raise Http404("Invalid tracking URL")

    try:
        verified, email_outbox = TrackingService().verify_click(
            tracking_id, original_url, request.GET.get("s", "")
        )
    except Exception as e:
        # Unchecked, the link may still lead within the store
        logger.error(f"Error checking email click: {e}", exc_info=True)
        verified, email_outbox = False, None

    # Generous, and only for addresses that are not links of the email: it slows a script
    # trying addresses, never a click on a real link
    if not verified and is_ratelimited(
        request,
        group="email_tracking.track_click",
        key="ip",
        rate="300/m",
        method="GET",
        increment=True,
    ):
        return HttpResponse(status=429)

    if verified:
        # The wrapper only wraps web links; anything else was not made by it
        if not _is_web_url(original_url):
            logger.warning("Click tracking blocked a URL scheme that is not a web one")
            raise Http404("Invalid tracking URL")
    elif not url_has_allowed_host_and_scheme(
        original_url,
        allowed_hosts=_store_hosts(request),
        require_https=request.is_secure(),
    ):
        logger.warning("Click tracking refused a link that is not in the email")
        raise Http404("Invalid tracking URL")

    if email_outbox is not None:
        try:
            EmailEvent.objects.create(
                email=email_outbox,
                event_type="clicked",
                occurred_at=timezone.now(),
                user_agent=request.META.get("HTTP_USER_AGENT", ""),
                ip_address=_get_client_ip(request),
                # A link of an email with secrets may carry a token in its path too
                event_data=(
                    {"url": original_url}
                    if may_count_clicks(email_outbox.template_type)
                    else {"host": urlsplit(original_url).netloc}
                ),
            )

            # Without the query: a link may carry a token
            logger.info(
                f"Email link clicked: outbox_id={email_outbox.id}, "
                f"to={email_outbox.to_email}, host={urlsplit(original_url).netloc}"
            )
        except Exception as e:
            logger.error(f"Error tracking email click: {e}", exc_info=True)

    # Redirect even when counting failed
    return HttpResponseRedirect(original_url)


def _is_web_url(url):
    """Whether a URL is an http(s) address or a path."""
    try:
        return urlsplit(url).scheme.lower() in ("http", "https", "")
    except ValueError:
        return False


def _store_hosts(request):
    """The hosts of the store, where an address not found in the email may still lead."""
    hosts = {request.get_host()}
    try:
        from django.contrib.sites.models import Site

        hosts.add(Site.objects.get_current().domain)
    except Exception:
        pass
    return hosts


def _return_pixel():
    """
    Return 1x1 transparent GIF pixel

    Returns:
        HttpResponse with GIF image
    """
    response = HttpResponse(TRACKING_PIXEL, content_type="image/gif")
    # Prevent caching
    response["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response["Pragma"] = "no-cache"
    response["Expires"] = "0"
    return response


def _get_client_ip(request):
    """The visitor's IP address (core.client_ip), or an empty string when there is none."""
    return client_ip(request) or ""

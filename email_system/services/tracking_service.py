"""
Email Tracking Service
Implements open and click tracking for emails using pixels and URL rewriting
"""

import html
import logging
import re
import uuid
from datetime import UTC, datetime, timedelta
from html.parser import HTMLParser
from urllib.parse import parse_qsl, quote, urlencode, urlparse, urlsplit, urlunparse

from django.conf import settings
from django.urls import reverse
from django.utils import timezone
from django.utils.crypto import constant_time_compare, salted_hmac
from django.utils.http import url_has_allowed_host_and_scheme

logger = logging.getLogger(__name__)

# Signs the address behind a counted link, so the click redirect only leads where the email did
CLICK_SIGNATURE_SALT = "email_system.tracking.click"

# {email_outbox_id}-{16 hex characters}, as _generate_tracking_id makes it
_TRACKING_ID_RE = re.compile(
    r"([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})-[0-9a-f]{16}",
    re.IGNORECASE,
)

# Links in emails sent before click links were signed (before 1.9.2) are proved by the
# stored email instead. That ends: only for emails created before this date (late enough
# for stores to have upgraded; EMAIL_UNSIGNED_CLICK_LINKS_BEFORE can move it), and only for
# 180 days after each was sent. From October 2027 it applies to no email, and
# _email_contains_link and its use in verify_click can be removed.
UNSIGNED_CLICK_LINKS_BEFORE = datetime(2027, 3, 31, tzinfo=UTC)
UNSIGNED_CLICK_LINKS_MAX_AGE = timedelta(days=180)

# A signature, as click_signature writes it
_SIGNATURE_QUERY_RE = re.compile(r"&s=[0-9a-f]{20}")

# A character reference in an attribute, as a browser reads it: one that ends with a semicolon
_CHARACTER_REFERENCE_RE = re.compile(r"&(?:[a-zA-Z][a-zA-Z0-9]*|#[0-9]+|#[xX][0-9a-fA-F]+);")

# Email template types that are marketing / re-engagement and therefore safe to
# tag for revenue attribution. Tagging TRANSACTIONAL email links (order/shipping
# confirmations, password reset, etc.) would create spurious "email" touches
# that misattribute a customer's *next* order to email, so anything not listed
# here — including a blank template_type — is deliberately NOT tagged.
#
# There is no marketing/transactional flag on the model; classification lives
# here. Extend this set (or the prefixes) when adding new marketing email types.
# All cart_abandoned* variants (1h/24h/48h/discount) are re-engagement, so a
# prefix is safe here. back_in_stock is NOT prefixed: the family includes the
# transactional back_in_stock_waitlist_confirmation, so its marketing members
# are listed explicitly instead.
_MARKETING_TEMPLATE_PREFIXES = ("cart_abandoned",)

# A transactional acknowledgement is never marketing, even under a marketing
# prefix — this guards against over-tagging *_confirmation / *_receipt types.
_TRANSACTIONAL_SUFFIXES = ("_confirmation", "_confirmed", "_receipt")

_MARKETING_TEMPLATE_TYPES = frozenset(
    {
        # Cart recovery
        "cart_recovered_thank_you",
        # Back-in-stock re-engagement (NOT back_in_stock_waitlist_confirmation)
        "back_in_stock",
        "back_in_stock_low_stock_warning",
        # Wishlist re-engagement (NOT wishlist_shared_confirmation, which is transactional)
        "wishlist_back_in_stock",
        "wishlist_price_drop",
        "wishlist_low_stock_warning",
        "wishlist_reminder_weekly",
        # Newsletter
        "newsletter",
        # Loyalty re-engagement
        "loyalty_points_expiring",
        "loyalty_birthday_bonus",
        "loyalty_anniversary_bonus",
        "loyalty_referral_bonus",
        "loyalty_double_points_event",
        # Content, review, welcome (broader scope)
        "blog_digest_weekly",
        "blog_post_published",
        "review_request",
        "account_welcome",
        "blog_subscriber_welcome",
    }
)


def is_marketing_template_type(template_type: str) -> bool:
    """True if emails of this template type should carry attribution UTM tags."""
    if not template_type:
        return False
    if template_type.endswith(_TRANSACTIONAL_SUFFIXES):
        return False
    if template_type in _MARKETING_TEMPLATE_TYPES:
        return True
    return any(template_type.startswith(p) for p in _MARKETING_TEMPLATE_PREFIXES)


class _LinkAddressParser(HTMLParser):
    """Collects the address of each link (<a href>) of an HTML body, as a browser reads it."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.addresses = []

    def handle_starttag(self, tag, attrs):
        if tag != "a":
            return
        # A browser follows the first href of a tag; text in another attribute is no link
        href = next((value for name, value in attrs if name == "href"), None)
        if href:
            self.addresses.append(href.strip())

    handle_startendtag = handle_starttag


# The start tag of a link; a quoted value may hold a ">"
_LINK_START_TAG_RE = re.compile(r"""<a(?=[\s>/])(?:[^>"']|"[^"]*"|'[^']*')*>""", re.IGNORECASE)

# One attribute of a start tag, read from where the previous one ended
_TAG_ATTRIBUTE_RE = re.compile(r"""\s*([^\s"'>/=]+)(?:\s*=\s*("[^"]*"|'[^']*'|[^\s"'=<>`]+))?""")


def _rewrite_link_addresses(html_body: str, rewrite) -> str:
    """Return the HTML with the href of each link (<a>) replaced as ``rewrite`` says.

    ``rewrite`` gets the address as written in the attribute and returns the new one, or
    None to leave it. Only a quoted href counts, and only the first of a tag, which is
    the one a browser follows; the rest of the HTML is left exactly as it was.
    """

    def rewrite_tag(match):
        tag = match.group(0)
        position = 2  # after "<a"
        while True:
            attribute = _TAG_ATTRIBUTE_RE.match(tag, position)
            if attribute is None or attribute.end() == position:
                return tag
            name, value = attribute.group(1), attribute.group(2)
            if name.lower() == "href":
                if not value or value[0] not in "\"'":
                    return tag
                new_address = rewrite(value[1:-1])
                if new_address is None:
                    return tag
                start, end = attribute.span(2)
                return f"{tag[:start]}{value[0]}{new_address}{value[0]}{tag[end:]}"
            position = attribute.end()

    return _LINK_START_TAG_RE.sub(rewrite_tag, html_body)


def _may_have_unsigned_links(outbox) -> bool:
    """Whether the links of an email may still be proved by the email itself."""
    before = getattr(settings, "EMAIL_UNSIGNED_CLICK_LINKS_BEFORE", None)
    created = outbox.created_at
    return (
        created is not None
        and created < (before or UNSIGNED_CLICK_LINKS_BEFORE)
        and created > timezone.now() - UNSIGNED_CLICK_LINKS_MAX_AGE
    )


def _link_addresses(html_body: str) -> list[str]:
    """The addresses of the links of an HTML body."""
    parser = _LinkAddressParser()
    try:
        parser.feed(html_body)
        parser.close()
    except Exception:
        logger.debug("tracking: could not read the links of an email", exc_info=True)
    return parser.addresses


# A host as written in a link: a name or an address and maybe a port, nothing a merge
# field or a template variable could still fill in
_LITERAL_HOST_RE = re.compile(r"[A-Za-z0-9.-]+(?::\d+)?")


def literal_link_hosts(html_body: str) -> frozenset:
    """The hosts that the links of an email, as written, point to.

    For the links of a campaign before it is filled in for each subscriber: a host that a
    subscriber's own value made up is not among them.
    """
    hosts = set()
    for address in _link_addresses(html_body or ""):
        try:
            parts = urlsplit(address)
        except ValueError:
            continue
        if parts.scheme.lower() in ("http", "https") and _LITERAL_HOST_RE.fullmatch(parts.netloc):
            hosts.update({parts.netloc, parts.netloc.lower()})
    return frozenset(hosts)


class TrackingService:
    """
    Handles email open and click tracking
    """

    def add_tracking(
        self,
        html_body: str,
        email_outbox_id: str,
        count_clicks: bool = True,
        count_offsite_links: bool = False,
        offsite_hosts=frozenset(),
    ) -> str:
        """
        Add tracking pixel and rewrite links for tracking

        Args:
            html_body: HTML email body
            email_outbox_id: EmailOutbox UUID
            count_offsite_links: Also count links to other sites. Only for a body the
                store wrote every link of: in an email made from a template, a customer's
                own text, a name for one, can come out as a link, and a counted link is
                signed to open wherever it points.
            offsite_hosts: Also count links to these other sites: the ones the store
                wrote links to (see ``literal_link_hosts``), such as in a campaign, whose
                links a subscriber's own values fill in.

        Returns:
            HTML with tracking added
        """
        # Generate tracking ID
        tracking_id = self._generate_tracking_id(email_outbox_id)

        # Add open tracking pixel
        html_with_pixel = self._add_open_tracking_pixel(html_body, tracking_id)

        # Derive the attribution campaign (None for transactional emails, which
        # must not be tagged).
        utm_campaign = self._attribution_campaign(email_outbox_id)

        # Rewrite links for click tracking (and attribution-tag internal
        # marketing links).
        html_with_tracking = self._add_link_tracking(
            html_with_pixel,
            tracking_id,
            utm_campaign,
            count_clicks=count_clicks,
            count_offsite_links=count_offsite_links,
            offsite_hosts=offsite_hosts,
        )

        logger.debug(f"Added tracking for email_outbox_id={email_outbox_id}")
        return html_with_tracking

    def _attribution_campaign(self, email_outbox_id) -> str | None:
        """utm_campaign for this email, or None if it should not be attributed.

        Prefers the specific campaign slug the sender stamped on the outbox
        (``attribution_campaign`` — set by Campaign Studio so revenue credits the
        exact campaign). Falls back to the coarse ``template_type`` for other
        marketing / re-engagement emails (see ``is_marketing_template_type``).
        Best-effort: any lookup failure returns None so tracking is never affected.
        """
        try:
            from email_system.models import EmailOutbox

            row = (
                EmailOutbox.objects.filter(id=email_outbox_id)
                .values("attribution_campaign", "template_type")
                .first()
            )
            if not row:
                return None
            if row["attribution_campaign"]:
                # Backstop against future drift: never attribution-tag transactional
                # mail even if a slug was somehow stamped on it — a stray "email" touch
                # would misattribute the recipient's next order. (Marketing types incl.
                # promotional_offers pass; only truly transactional types are blocked.)
                from accounts.constants import TRANSACTIONAL_EMAIL_TYPES

                if row["template_type"] in TRANSACTIONAL_EMAIL_TYPES:
                    return None
                return row["attribution_campaign"]
            template_type = row["template_type"]
            return template_type if is_marketing_template_type(template_type) else None
        except Exception:
            logger.debug("attribution: could not resolve email campaign", exc_info=True)
            return None

    def _generate_tracking_id(self, email_outbox_id: str) -> str:
        """
        Generate unique tracking ID

        Format: {email_outbox_id}-{random_token}
        The random token helps prevent tracking pixel caching
        """
        random_token = uuid.uuid4().hex[:16]
        return f"{email_outbox_id}-{random_token}"

    def _add_open_tracking_pixel(self, html_body: str, tracking_id: str) -> str:
        """
        Add 1x1 transparent tracking pixel to email

        Pixel is added before closing </body> tag
        """
        # Build pixel URL (relative path, will be absolute in production)
        pixel_path = reverse("email_tracking:track_open", args=[tracking_id])

        # Use absolute URL with site domain
        pixel_url = self._get_absolute_url(pixel_path)

        # Create pixel image tag
        pixel_html = (
            f'<img src="{pixel_url}" '
            f'width="1" height="1" '
            f'style="display:none;width:1px;height:1px" '
            f'alt="" />'
        )

        # Insert before </body>
        if "</body>" in html_body.lower():
            # Case-insensitive replace
            html_body = re.sub(r"</body>", f"{pixel_html}</body>", html_body, flags=re.IGNORECASE)
        else:
            # No body tag, append to end
            html_body += pixel_html

        return html_body

    def _add_link_tracking(
        self,
        html_body: str,
        tracking_id: str,
        utm_campaign: str = None,
        count_clicks: bool = True,
        count_offsite_links: bool = False,
        offsite_hosts=frozenset(),
    ) -> str:
        """
        Rewrite all links to go through tracking redirect

        Preserves original URL as parameter
        Skips unsubscribe links and anchor links

        When ``utm_campaign`` is set (marketing emails only), internal storefront
        links additionally carry ``utm_source=email&utm_medium=email&utm_campaign``
        so the eventual landing is captured as an email touch by the attribution
        engine. External links and links that already carry UTM are left alone.
        """
        # Resolve the store host once (not per-link) for the internal check.
        site_host = self._site_host()
        site_netloc = self._site_netloc()

        def wrapped(original_url):
            """The counted address for a link's href, or None to leave the link as it is."""
            if not original_url.strip():
                return None

            # Skip anchor links (#)
            if original_url.startswith("#"):
                return None

            # Skip mailto: links
            if original_url.startswith("mailto:"):
                return None

            # Skip javascript: links
            if original_url.startswith("javascript:"):
                return None

            # Skip tracking URLs (prevent double-wrapping)
            if "/track/click/" in original_url:
                return None

            # Skip unsubscribe / opt-out links: clicking one only opts the
            # recipient out, so wrapping it would record a spurious "clicked"
            # event and inflate click analytics.
            if self._is_unsubscribe_url(original_url):
                return None

            # Links that may carry a token stay as they are: a counted link is stored, token
            # and all, and so is the page an attributed link lands on
            if not count_clicks:
                return None

            # The address a browser opens: the attribute read as HTML, so a link written with
            # &amp; between its parameters keeps them apart
            original_url = _CHARACTER_REFERENCE_RE.sub(
                lambda ref: html.unescape(ref.group(0)), original_url
            )

            # Only web links: the redirect leads nowhere else, so a tel: link would stop working
            try:
                scheme = urlsplit(original_url).scheme.lower()
            except ValueError:
                return None
            if scheme not in ("", "http", "https"):
                return None

            # A counted link is signed to open where it points, so a link to another site
            # only where the store wrote every link, or that site's (see add_tracking)
            if not count_offsite_links and not url_has_allowed_host_and_scheme(
                original_url, allowed_hosts={site_netloc, *offsite_hosts}
            ):
                return None

            # Attribution-tag internal marketing links (no-op otherwise).
            original_url = self._append_attribution_utm(original_url, utm_campaign, site_host)

            return html.escape(self.click_url(tracking_id, original_url))

        # Only the href of a real link: not a stylesheet (<link href>, a web font), and not
        # text that reads like a link
        return _rewrite_link_addresses(html_body, wrapped)

    def click_url(self, tracking_id: str, url: str) -> str:
        """The address that counts a click on ``url`` in an email, then opens it.

        It carries a signature of the email and the address, without which the redirect
        would not leave the store.
        """
        tracking_path = reverse("email_tracking:track_click", args=[tracking_id])
        tracking_url = self._get_absolute_url(tracking_path)
        signature = self.click_signature(tracking_id, url)
        return f"{tracking_url}?url={quote(url)}&s={signature}"

    def click_signature(self, tracking_id: str, url: str, secret=None) -> str:
        """Sign the pairing of an email's tracking id and a link address in it."""
        return salted_hmac(
            CLICK_SIGNATURE_SALT, f"{tracking_id}|{url}", secret=secret, algorithm="sha256"
        ).hexdigest()[:20]

    def has_valid_click_signature(self, tracking_id: str, url: str, signature: str) -> bool:
        """Whether ``signature`` was made for this link, with the current or an earlier key."""
        if not signature:
            return False
        keys = [settings.SECRET_KEY, *getattr(settings, "SECRET_KEY_FALLBACKS", [])]
        return any(
            constant_time_compare(signature, self.click_signature(tracking_id, url, secret=key))
            for key in keys
        )

    def verify_click(self, tracking_id: str, url: str, signature: str = ""):
        """Check that a clicked address is a link the store wrapped in that email.

        The signature proves it. An email sent before links were signed proves it by
        containing the link exactly as it was wrapped, for a while (see
        ``UNSIGNED_CLICK_LINKS_BEFORE``). Returns ``(verified, outbox)``, where ``outbox``
        is the email, or None unless the link is verified and the email exists.
        """
        from email_system.models import EmailOutbox

        outbox_id = self.parse_tracking_id(tracking_id)
        if not outbox_id:
            return False, None
        outbox = EmailOutbox.objects.filter(id=outbox_id).defer("html_body", "text_body").first()
        if self.has_valid_click_signature(tracking_id, url, signature):
            return True, outbox
        if (
            outbox is not None
            and _may_have_unsigned_links(outbox)
            and self._email_contains_link(outbox.html_body, tracking_id, url)
        ):
            return True, outbox
        return False, None

    def _email_contains_link(self, html_body: str, tracking_id: str, url: str) -> bool:
        """Whether the email links to ``url`` wrapped for ``tracking_id``.

        ``url`` is the address as the redirect received it, decoded once; quoting it again
        gives the text the wrapper wrote. The email is read as a browser reads it, and only
        the whole address of a link counts: not the start of a longer one, nor text that
        merely reads like a link, in the body or in another attribute of a tag, which a
        customer's name, say, could have become before links were signed.
        """
        if not html_body or not url:
            return False
        tracking_path = reverse("email_tracking:track_click", args=[tracking_id])
        query = f"url={quote(url)}"
        for href in _link_addresses(html_body):
            try:
                parts = urlsplit(href)
            except ValueError:
                continue
            # Unsigned, or signed with a key the store no longer has
            rest = parts.query[len(query) :]
            if (
                parts.path == tracking_path
                and parts.query.startswith(query)
                and (rest == "" or _SIGNATURE_QUERY_RE.fullmatch(rest))
            ):
                return True
        return False

    def _site_host(self) -> str:
        """The store's own hostname, for the internal-link check."""
        try:
            return urlparse(self._get_absolute_url("/")).hostname or ""
        except Exception:
            return ""

    def _site_netloc(self) -> str:
        """The store's own host and port, as a link to the store names them."""
        try:
            return urlparse(self._get_absolute_url("/")).netloc
        except Exception:
            return ""

    # Path segment shared by the account, blog and Campaign Studio unsubscribe
    # routes (e.g. /account/unsubscribe/<token>/, /blog/unsubscribe/<token>/,
    # /marketing/unsubscribe/<token>/). Matching the segment keeps every
    # opt-out route classified the same way without hardcoding each prefix.
    # Opt-out and preference links: often personal, with a token in the path
    _UNSUBSCRIBE_PATH_SEGMENTS = ("/unsubscribe/", "/preferences/")

    def _is_unsubscribe_url(self, url: str) -> bool:
        """True if the URL points at an unsubscribe / opt-out or preferences route."""
        try:
            path = urlparse(url).path
        except Exception:
            path = url
        return any(segment in path for segment in self._UNSUBSCRIBE_PATH_SEGMENTS)

    def _is_internal_url(self, url: str, site_host: str) -> bool:
        """Relative URLs, or absolute URLs on the store's own host, are internal."""
        try:
            parsed = urlparse(url)
        except Exception:
            return False
        if not parsed.scheme and not parsed.netloc:
            return True  # relative path
        return bool(parsed.hostname) and parsed.hostname == site_host

    def _append_attribution_utm(self, url: str, utm_campaign: str, site_host: str) -> str:
        """Append email attribution UTM to an internal URL.

        No-op when there is no campaign, the URL is external, or it already
        carries UTM (never double-tag). Existing query params are preserved.
        """
        if not utm_campaign or not self._is_internal_url(url, site_host):
            return url
        try:
            parsed = urlparse(url)
            # Keep the pair list (not a dict) so repeated query keys — e.g.
            # ?filter=a&filter=b on a category link — are preserved, not collapsed.
            pairs = parse_qsl(parsed.query, keep_blank_values=True)
            if any(key == "utm_source" for key, _ in pairs):
                return url  # already tagged upstream — respect it
            pairs = pairs + [
                ("utm_source", "email"),
                ("utm_medium", "email"),
                ("utm_campaign", utm_campaign),
            ]
            return urlunparse(parsed._replace(query=urlencode(pairs)))
        except Exception:
            return url

    def _get_absolute_url(self, path: str) -> str:
        """
        Convert relative path to absolute URL

        Uses SITE_URL from settings or constructs from current site
        """
        # Try to get site URL from settings
        site_url = getattr(settings, "SITE_URL", None)

        if not site_url:
            # Try to get from current site
            try:
                from django.contrib.sites.models import Site

                current_site = Site.objects.get_current()
                protocol = "https" if getattr(settings, "SECURE_SSL_REDIRECT", False) else "http"
                site_url = f"{protocol}://{current_site.domain}"
            except Exception as e:
                logger.warning(f"Could not determine site URL: {e}")
                # Fallback to localhost for development
                site_url = "http://localhost:8000"

        # Ensure path starts with /
        if not path.startswith("/"):
            path = f"/{path}"

        return f"{site_url}{path}"

    def parse_tracking_id(self, tracking_id: str) -> str | None:
        """
        Parse tracking ID to extract email_outbox_id

        Args:
            tracking_id: Tracking ID in format {uuid}-{16_char_token}

        Returns:
            email_outbox_id UUID or None if it is not a tracking ID this service makes
        """
        match = _TRACKING_ID_RE.fullmatch(tracking_id or "")
        return match.group(1) if match else None

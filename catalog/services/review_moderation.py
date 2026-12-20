"""
Review moderation rules.

When a customer's review is published, and when an edit sends it back to the
merchant for approval. The store's "auto-approve reviews" setting decides both.
Also which image links a customer may put on a review.
"""

import ipaddress
from dataclasses import dataclass
from urllib.parse import unquote, urlsplit

# What shoppers read on a review. Changing any of these needs approval again.
MODERATED_REVIEW_FIELDS = ("rating", "title", "comment", "images")

# Images a customer may attach to one review, and the longest link accepted.
MAX_REVIEW_IMAGES = 5
MAX_REVIEW_IMAGE_URL_LENGTH = 500


def reviews_are_auto_approved() -> bool:
    """Whether the store publishes new and edited customer reviews without approval."""
    from core.models import SiteSettings

    return bool(SiteSettings.get_settings().auto_approve_reviews)


def edit_changes_published_content(review, changes) -> bool:
    """Whether an edit changes what shoppers read: the rating, title, comment or images."""
    return any(
        field in changes and changes[field] != getattr(review, field)
        for field in MODERATED_REVIEW_FIELDS
    )


def approval_after_author_edit(review, changes) -> bool:
    """
    Whether a review is still approved after its author edits it.

    A changed rating, title, comment or images goes back for approval unless
    the store auto-approves reviews. An edit never approves a review that was
    not approved before.
    """
    if not review.is_approved:
        return False
    if not edit_changes_published_content(review, changes):
        return True
    return reviews_are_auto_approved()


DEFAULT_PORTS = {"http": 80, "https": 443}


def _hostname(host):
    """The host name in "host" or "host:port", lower-cased, or None."""
    try:
        return urlsplit(f"//{host}").hostname
    except ValueError:
        return None


def _is_local_or_ip(hostname) -> bool:
    """Whether a host name is a loopback name or an IP address literal."""
    if hostname == "localhost" or hostname.endswith(".localhost"):
        return True
    try:
        ipaddress.ip_address(hostname)
    except ValueError:
        return False
    return True


def _storage_location():
    """
    Where the storage backend serves stored files: (host name, port, path prefix).

    Read from the URL it gives a sample file name, so it matches the real layout:
    /media/ for files on the store's own disk, the bucket's root for S3, which
    has no media/ prefix. The host name and port are None for a relative URL.
    """
    from django.conf import settings
    from django.core.files.storage import default_storage

    try:
        sample = default_storage.url("review-image-probe.jpg")
    except Exception:  # a misconfigured backend: fall back to MEDIA_URL
        sample = f"{settings.MEDIA_URL}review-image-probe.jpg"
    try:
        parts = urlsplit(sample)
        host = parts.hostname
    except ValueError:  # an unparsable MEDIA_URL: no storage host
        return None, None, "/media/"
    try:
        port = parts.port
    except ValueError:
        port = None
    return host, port, parts.path.rsplit("/", 1)[0] + "/"


@dataclass(frozen=True)
class MediaLocations:
    """Where this store serves media from, resolved once and reused."""

    hosts: frozenset  # host names a store media link may use
    storage_host: str | None  # the storage backend's host, when absolute
    storage_port: int | None
    storage_prefix: str  # path the storage backend serves files under
    media_path: str  # MEDIA_URL's path, for links on the store's own domain
    static_path: str  # STATIC_URL's path, never accepted


def store_media_locations(request=None) -> MediaLocations:
    """
    Where this store serves media from: the store's domain (Site), the domain
    configured for it (domain settings), and the storage host when media lives
    elsewhere (S3, or an absolute MEDIA_URL). Never a loopback name or an IP
    address. The host a request came in on is not used: it can be any allowed
    host, local ones included.

    Reading these costs a query, so with a request it is worked out once and kept
    on the request: a page of reviews with images checks them all against one.
    """
    from django.conf import settings

    request = getattr(request, "_request", request)  # a DRF request wraps Django's
    cached = getattr(request, "_spwig_store_media_locations", None)
    if cached is not None:
        return cached

    storage_host, storage_port, storage_prefix = _storage_location()
    hosts = {storage_host}
    try:
        from django.contrib.sites.models import Site

        hosts.add(_hostname(Site.objects.get(pk=1).domain))
    except Exception:
        pass
    try:
        from domain_ssl.services.domain_service import get_current_domain

        hosts.add(_hostname(get_current_domain()))
    except Exception:
        pass
    try:
        media_path = urlsplit(settings.MEDIA_URL).path or "/media/"
        static_path = urlsplit(settings.STATIC_URL or "").path
    except ValueError:
        media_path, static_path = "/media/", ""
    locations = MediaLocations(
        hosts=frozenset(host for host in hosts if host and not _is_local_or_ip(host)),
        storage_host=storage_host,
        storage_port=storage_port,
        storage_prefix=storage_prefix,
        media_path=media_path,
        static_path=static_path,
    )
    if request is not None:
        try:
            request._spwig_store_media_locations = locations
        except AttributeError:
            pass
    return locations


def store_media_hosts() -> set:
    """Host names this store serves media from (see store_media_locations)."""
    return set(store_media_locations().hosts)


def is_store_media_url(url, locations=None) -> bool:
    """
    Whether a link points at a picture in this store's media.

    Only http(s) links, either on the storage host under the path the storage
    backend serves files from (its own port allowed), or on the store's own
    domain under the MEDIA_URL path on the scheme's default port. Never under
    STATIC_URL. Anything else, javascript: and data: links included, is refused.
    Pass ``locations`` (store_media_locations()) when checking many links.
    """
    if not isinstance(url, str) or len(url) > MAX_REVIEW_IMAGE_URL_LENGTH:
        return False
    if "\\" in url or any(ch.isspace() or ord(ch) < 32 or ord(ch) == 127 for ch in url):
        return False
    try:
        parts = urlsplit(url)
        hostname = parts.hostname
        port = parts.port
    except ValueError:  # a malformed host or port
        return False
    if parts.scheme not in DEFAULT_PORTS or not hostname or _is_local_or_ip(hostname):
        return False
    if parts.username is not None or parts.password is not None:
        return False
    path = parts.path
    if ".." in unquote(path):
        return False

    locations = locations or store_media_locations()
    if locations.static_path not in ("", "/") and path.startswith(locations.static_path):
        return False
    if hostname not in locations.hosts:
        return False

    default_port = DEFAULT_PORTS[parts.scheme]
    if port is None:
        port = default_port
    if hostname == locations.storage_host:
        return path.startswith(locations.storage_prefix) and port in (
            default_port,
            locations.storage_port,
        )
    # The store's own domain: media under MEDIA_URL's path, on the default port.
    return path.startswith(locations.media_path) and port == default_port


def _is_media_path(link) -> bool:
    """Whether a link is a path on this store under the MEDIA_URL path (/media/...)."""
    from django.conf import settings

    media_path = urlsplit(settings.MEDIA_URL).path or "/media/"
    if not media_path.startswith("/") or link.startswith("//") or not is_safe_link_text(link):
        return False
    return link.startswith(media_path) and ".." not in unquote(link)


def _image_link(item):
    """The link in a stored image item: the string itself, or a dict's url/src."""
    if isinstance(item, dict):
        item = item.get("url") or item.get("src")
    return item if isinstance(item, str) else None


def review_is_imported(review) -> bool:
    """Whether a review came from another platform through a migration."""
    return bool(review.migration_job_id or review.external_id)


def shown_review_image(review, item, locations=None):
    """
    The link to show shoppers for one stored image item, or None to hide it.

    Customer reviews show only links to this store's media (absolute, or a
    /media/ path). Reviews imported by a migration keep their source platform's
    http(s) links. Anything else, including dict items and items stored before
    image links were checked, is hidden. Pass ``locations`` when checking many.
    """
    if review_is_imported(review):
        link = _image_link(item)
        if not link or not is_safe_link_text(link):
            return None
        try:
            parts = urlsplit(link)
            parts.port  # noqa: B018 - raises ValueError for a malformed port
        except ValueError:  # unparsable, e.g. "https://[broken/a.jpg": hide it
            return None
        return link if parts.scheme in DEFAULT_PORTS and parts.hostname else None
    if not isinstance(item, str):
        return None
    if is_store_media_url(item, locations) or _is_media_path(item):
        return item
    return None


def is_safe_link_text(link) -> bool:
    """No whitespace, control characters or backslashes, and not overly long."""
    return (
        len(link) <= MAX_REVIEW_IMAGE_URL_LENGTH
        and "\\" not in link
        and not any(ch.isspace() or ord(ch) < 32 or ord(ch) == 127 for ch in link)
    )


def shown_review_images(review, locations=None, request=None) -> list:
    """The image links on a review that are shown to shoppers (see shown_review_image).

    Store media locations are only looked up when the review has images to check,
    and only once per request when ``request`` is given.
    """
    items = review.images or []
    if not items:
        return []
    if locations is None and not review_is_imported(review):
        locations = store_media_locations(request)
    return [
        link for link in (shown_review_image(review, item, locations) for item in items) if link
    ]


def reviews_with_hidden_images(queryset=None):
    """
    Reviews holding image items the storefront hides, with those items.

    Yields (review, [hidden items]). Used to find items stored before image links
    were checked, so the merchant can look at them again.
    """
    from catalog.models import ProductReview

    queryset = ProductReview.objects.all() if queryset is None else queryset
    locations = store_media_locations()
    for review in queryset.exclude(images=[]).order_by("pk").iterator():
        hidden = [
            item for item in review.images or [] if not shown_review_image(review, item, locations)
        ]
        if hidden:
            yield review, hidden
